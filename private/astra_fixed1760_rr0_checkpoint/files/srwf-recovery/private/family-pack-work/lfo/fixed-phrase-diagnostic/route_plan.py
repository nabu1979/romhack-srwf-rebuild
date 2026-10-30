"""Read-only, hash-bound immutable phrase route proposal. Does not write SFSC/VAB.

The selection rule admits an entire source region only when its active LFO exceeds
30 Hz, the first/steady ordered note+control trajectories match, and every note
can be bound uniquely to both existing wire streams. No manual event exceptions.
The output is a proposal, never an installed route or audio acceptance.
"""
from pathlib import Path
from fractions import Fraction
from math import ceil
import hashlib, json, struct, sys

P=Path(__file__).resolve().parent
ROOT=P.parents[4]
CACHE=ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-14'
TOOLS=ROOT/'srwf-recovery/private/astra-common-converter'
sys.path[:0]=[str(TOOLS),str(TOOLS/'lfo'),str(ROOT/'srwf-code-recovery/tools')]
from common_pipeline import parse_record, BGM_SHA, DRIVER_SHA
from scsp_lfo import frequency_hz

sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED_PLAN='17a9c524359cf648fcdc7300a1c9272c3f0bd522a086818da9fc71ffa69a9e4b'
EXPECTED_STREAM={'first':'3e9bbc985b0c77a5c8b5b90fbac23ef7d9c4380be6cba817f5dc2129db67fef2',
                 'loop':'fdd5159a43019bcd5e002b8a1eb7567ebd065c48698f7b31aeb5796d4d10fa52'}
EXPECTED_VH='197ec1a5c6efddb2f649af248e9efde91ede03b9d5ecba3937bf7abc9febaa7c'
TAIL=65474

def read_vlq(data,pos):
    value=0
    for i in range(5):
        if pos>=len(data):raise ValueError('truncated VLQ')
        b=data[pos];pos+=1
        if i==0 and b==128 or value>0x1ffffff:raise ValueError('invalid VLQ')
        value=(value<<7)|(b&127)
        if b<128:return value,pos
    raise ValueError('long VLQ')

def notes_wire(data):
    if len(data)<28 or data[:4]!=b'SFSC':raise ValueError('invalid SFSC')
    version,ppqn,loop,end,count,size=struct.unpack_from('<IIIIII',data,4)
    if version!=2 or size!=len(data)-28:raise ValueError('SFSC shape')
    pos=28;tick=0;notes=[];bends=[]
    for index in range(count):
        offset=pos;delta,pos=read_vlq(data,pos);tick+=delta
        if pos>=len(data):raise ValueError('truncated event')
        tag=data[pos];pos+=1;kind=tag>>4;channel=tag&15
        if kind==1:
            if pos+8>len(data):raise ValueError('short note')
            body_offset=pos
            key,velocity,program,sample,pitch,region=struct.unpack_from('<BBBBHH',data,pos);pos+=8
            duration,pos=read_vlq(data,pos)
            if not duration or not 0<pitch<=0x3fff or not velocity:raise ValueError('invalid note')
            notes.append(dict(index=index,offset=offset,tick=tick,duration=duration,channel=channel,key=key,
                              velocity=velocity,program=program,sample=sample,region=region,pitch=pitch,body_offset=body_offset))
        else:
            width={2:2,3:1,4:2,5:4}.get(kind)
            if width is None or pos+width>len(data) or (kind==5 and channel):raise ValueError('event kind')
            if kind==4:
                value=struct.unpack_from('<H',data,pos)[0]
                if value>127:raise ValueError('invalid bend')
                bends.append(dict(index=index,tick=tick,channel=channel,value=value,body_offset=pos))
            pos+=width
        if tick>end:raise ValueError('tick exceeds end')
    if pos!=len(data):raise ValueError('SFSC trailing bytes')
    return dict(ppqn=ppqn,loop=loop,end=end,count=count,notes=notes,bends=bends)

def note_key(n):return tuple(n[k]for k in ('tick','duration','channel','key','velocity','program','sample_id','region_id'))

def wire_key(n):return tuple(n[k]for k in ('tick','duration','channel','key','velocity','program','sample','region'))

def control_context(section,n,tail_ticks):
    cs=[c for c in section['controls_and_flow'] if c.get('channel')==n['channel']]
    before=[c for c in cs if (c['tick'],c['event_order']) < (n['tick'],n['event_order']) and c['type']=='bend']
    if not before:raise ValueError('missing onset bend provenance')
    onset=max(before,key=lambda c:(c['tick'],c['event_order']))['value']
    # All channel controls, not only bends, are included in the immutable
    # equality certificate, although only bend is baked into carrier pitch.
    events=[]
    for c in cs:
        if (c['tick'],c['event_order']) <= (n['tick'],n['event_order']):continue
        if c['tick']>=n['tick']+n['duration']+tail_ticks:continue
        events.append({k:(v-n['tick'] if k=='tick' else v) for k,v in c.items()
                       if k not in ('offset','event_order','channel')})
    return {'onset_bend':onset,'relative_controls':events}

def build_plan(plans,streams,tempo,ppqn,native_programs,sample_count):
    if tempo<=0 or ppqn<=0:raise ValueError('tempo/ppqn')
    # Upper output-frame rounding is a nominal score model, NOT an actual
    # KOFF deadline or guarantee of bounded pause/skew.
    tail_ticks=ceil(Fraction(TAIL*ppqn*1_000_000,44100*tempo))
    for stream in streams.values():
        if stream['ppqn']!=ppqn:raise ValueError('stream PPQN')
    regions=plans['first']['regions'];loop_regions=plans['loop']['regions']
    candidates=[r for r in regions if r['pitch_lfo_depth'] and frequency_hz(r['lfo_frequency'])>30]
    if len(candidates)!=1:raise ValueError('expected exactly one fast region in this bounded run')
    region=candidates[0];rid=region['region_id']
    if loop_regions[rid]!=region:raise ValueError('first/steady region mismatch')
    if (region['amp_lfo_depth'] or region['adsr']['release']!=15 or
        region['adsr']['key_rate_scale_reference']!=0 or region['loop_mode']!='forward'):
        raise ValueError('unsupported envelope/sample topology')
    first=[n for n in plans['first']['notes'] if n['region_id']==rid]
    loop=[n for n in plans['loop']['notes'] if n['region_id']==rid]
    if len(first)!=3 or len(loop)!=3:raise ValueError('three-note bounded scope')
    channels={n['channel'] for n in first+loop}
    if len(channels)!=1:raise ValueError('single exclusive channel required')
    channel=channels.pop()
    for side in ('first','loop'):
        if any(n['channel']==channel and n['region_id']!=rid for n in plans[side]['notes']):
            raise ValueError('channel contains other notes')
        if any(n.get('channel')==channel for n in plans[side]['silent_notes']):
            raise ValueError('channel contains silent/unresolved notes')
        if any(n['channel']==channel and n['region']!=rid for n in streams[side]['notes']):
            raise ValueError('wire channel contains other notes')
        source_bends=[(c['tick'],c['value']) for c in plans[side]['controls_and_flow']
                      if c.get('channel')==channel and c['type']=='bend']
        wire_bends=[(c['tick'],c['value']) for c in streams[side]['bends'] if c['channel']==channel]
        if source_bends!=wire_bends:raise ValueError('source/wire bend mismatch')
        # Ensure the certified source release window does not overlap a later
        # channel note, including steady-to-steady wrap.
        ns=[n for n in plans[side]['notes'] if n['channel']==channel]
        span=streams[side]['end']-streams[side]['loop']
        if span<=0:raise ValueError('invalid loop')
        starts=[n['tick'] for n in ns]+[n['tick']+span for n in ns]
        if any(any(n['tick']<t<n['tick']+n['duration']+tail_ticks for t in starts) for n in ns):
            raise ValueError('channel note overlaps source-tail window')
    # Every source event and surrounding channel control window must match.
    if len(regions)+3>65536 or native_programs+3>128 or sample_count+3>255:raise ValueError('target table limit')
    routes=[]
    for i,(a,b) in enumerate(zip(first,loop)):
        if note_key(a)!=note_key(b) or a['event_order']!=b['event_order']:raise ValueError('first/steady note mismatch')
        ca=control_context(plans['first'],a,tail_ticks);cb=control_context(plans['loop'],b,tail_ticks)
        if ca!=cb:raise ValueError('first/steady control mismatch')
        match={}
        for kind in ('first','loop'):
            found=[w for w in streams[kind]['notes'] if wire_key(w)==note_key(a)]
            if len(found)!=1:raise ValueError('missing or ambiguous wire note')
            match[kind]={'index':found[0]['index'],'offset':found[0]['offset']}
        gate=ceil(Fraction(a['duration']*tempo*44100,ppqn*1_000_000))
        half=ceil(Fraction(gate+TAIL,2));size=16*ceil(Fraction(half,28))+16
        routes.append({'source_event_order':a['event_order'],'tick':a['tick'],'duration':a['duration'],
                       'channel':a['channel'],'key':a['key'],'velocity':a['velocity'],
                       'source_program':a['program'],'source_region':rid,'source_sample':a['sample_id'],
                       'wire':match,'derived_region':len(regions)+i,'derived_sample':sample_count+i,
                       'derived_native_program':native_programs+i,'gate_frames_nominal':gate,
                       'source_release_bound_frames':TAIL,'half_rate_frames':half,'proposed_adpcm_bytes':size,
                       'control_context':ca})
    return {'routes':routes,'tail_window_ticks_ceil':tail_ticks,'native_pitch':2048,'source_rate':44100,
            'stored_rate':22050,'exclusive_channel':channel,
            'bend_events_to_neutralize':{k:sum(b['channel']==channel for b in v['bends']) for k,v in streams.items()},
            'sample_bytes':sum(r['proposed_adpcm_bytes']for r in routes),
            'limits':['Chosen phase approximate, free-running phase not inferred.',
                      'Score timing nominal; late KOFF/pause/controls can exceed waveform.',
                      'No reverb/SE allocation, real audio, quality or whole-F qualification.',
                      'Plan only; no score, baseline, VAB, media or runtime changed.']}

def rewrite_stream(data,kind,plan):
    """Pure local byte rewrite: preserve ordering/timing/other events exactly.

    Return bytes and evidence; no source file or publication is modified. Use
    only after exact input hashes and exclusive-channel proof in load().
    """
    if kind not in ('first','loop'):raise ValueError('stream kind')
    expected=EXPECTED_STREAM[kind]
    if sha(data)!=expected:raise ValueError('unrecognized input stream')
    parsed=notes_wire(data);out=bytearray(data);changed=[]
    for route in plan['routes']:
        match=[n for n in parsed['notes'] if n['index']==route['wire'][kind]['index'] and n['offset']==route['wire'][kind]['offset']]
        if len(match)!=1:raise ValueError('route offset mismatch')
        n=match[0];expected_note=(route['tick'],route['duration'],route['channel'],route['key'],route['velocity'],route['source_program'],route['source_sample'],route['source_region'])
        if wire_key(n)!=expected_note:raise ValueError('route identity mismatch')
        b=n['body_offset'];out[b+3]=route['derived_sample'];struct.pack_into('<H',out,b+4,plan['native_pitch']);struct.pack_into('<H',out,b+6,route['derived_region'])
        changed.append(n['index'])
    neutralized=[]
    for bend in parsed['bends']:
        if bend['channel']==plan['exclusive_channel']:
            struct.pack_into('<H',out,bend['body_offset'],64);neutralized.append(bend['index'])
    if len(neutralized)!=plan['bend_events_to_neutralize'][kind]:raise ValueError('bend census mismatch')
    decoded=notes_wire(bytes(out))
    if len(out)!=len(data) or decoded['count']!=parsed['count'] or decoded['end']!=parsed['end']:
        raise ValueError('wire structure changed')
    return bytes(out),{'sha256':sha(out),'note_indices':changed,'neutralized_bends':len(neutralized),
                       'input_sha256':expected,'scope':'memory only; no file, VAB, media or runtime change'}

def load():
    planbytes=(CACHE/'shared-plans.json').read_bytes();vh=(CACHE/'staged.vh').read_bytes()
    if sha(planbytes)!=EXPECTED_PLAN or sha(vh)!=EXPECTED_VH:raise ValueError('canonical input hash')
    inputs=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
    raw=(inputs/'BGM.BIN').read_bytes();driver=(inputs/'SDDRVS.TSK').read_bytes()
    if sha(raw)!=BGM_SHA or sha(driver)!=DRIVER_SHA:raise ValueError('original input hash')
    source=parse_record(raw,driver,14);tempos={t[1]for t in source['tempos']}
    if len(tempos)!=1:raise ValueError('changing tempo unsupported')
    streams={}
    for kind,fn in (('first','first.sfsc'),('loop','steady.sfsc')):
        blob=(CACHE/fn).read_bytes()
        if sha(blob)!=EXPECTED_STREAM[kind]:raise ValueError('SFSC input hash')
        streams[kind]=notes_wire(blob)
    _,_,_,_,_,native,_,samples,*_=struct.unpack_from('<4sIIIHHHHBBBBI',vh)
    plan=build_plan(json.loads(planbytes),streams,tempos.pop(),source['ppqn'],native,samples)
    plan['source_sha256']={'BGM.BIN':BGM_SHA,'SDDRVS.TSK':DRIVER_SHA,'shared-plans.json':EXPECTED_PLAN,
                           'first.sfsc':EXPECTED_STREAM['first'],'steady.sfsc':EXPECTED_STREAM['loop'],
                           'staged.vh':EXPECTED_VH}
    return plan

if __name__=='__main__':
    # No default artifact write. Redirection, if desired, must be to a new path.
    print(json.dumps(load(),indent=2))
