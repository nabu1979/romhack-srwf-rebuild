"""Private paired-clock C/Python differential. No audio/media output.
Uses explicit synthetic startup snapshot; does not validate native queue latency.
"""
import ctypes as C
import hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from layer_note_stream import pack
from layer_score import decode
from layer_loop_profile import unify
from ss_layer_plan import plan_loop_carry
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from spu_loop_resample import corrected_pitch
from source_tempo_state import TempoState,Segment
from source_note_clock import NoteClock,Event
ROOT=Path(__file__).resolve().parents[1]
U=C.c_uint32;B=C.c_uint8;H=C.c_uint16;I=C.c_int32
class Region(C.Structure):_fields_=[('program',B),('sample',B)]
class Cursor(C.Structure):_fields_=[('offset',U),('index',U),('tick',U)]
class Stream(C.Structure):_fields_=[('data',C.POINTER(B)),('regions',C.POINTER(Region))]+[(n,U)for n in ('size','ppqn','loop_start','end_tick','count','region_count')]+[('programs',H),('samples',H)]
class CE(C.Structure):_fields_=[(n,U)for n in ('tick','duration','tempo')]+[('pitch',H),('region',H)]+[(n,B)for n in ('kind','channel','key','velocity','program','sample','controller','value')]
class TS(C.Structure):_fields_=[('duration_ticks',U),('tempo',U)]
class Tempo(C.Structure):_fields_=[('segments',C.POINTER(TS))]+[(n,U)for n in ('count','ppqn','loop_index','current_index','remaining_q8','increment_q8')]
ON=C.CFUNCTYPE(C.c_int,C.c_void_p,U,U,C.POINTER(CE));OFF=C.CFUNCTYPE(None,C.c_void_p,U,U)
CONTROL=C.CFUNCTYPE(C.c_int,C.c_void_p,U,C.POINTER(CE));CANCEL=C.CFUNCTYPE(None,C.c_void_p,U)
class IO(C.Structure):_fields_=[('context',C.c_void_p),('on',ON),('off',OFF),('control',CONTROL),('cancel',CANCEL)]
class Silent(C.Structure):_fields_=[('before_event_index',U),('tick',U),('duration',U),('channel',B),('key',B)]
class Gate(C.Structure):_fields_=[('id',U),('remaining_q8',I),('active',B),('layers',B),('channel',B),('key',B),('released',B)]
class Player(C.Structure):_fields_=[('first',Stream),('steady',Stream),('cursor',Cursor),('next',CE),('wire_next',CE),('tempo',Tempo),('io',IO),('first_groups',C.POINTER(B)),('steady_groups',C.POINTER(B)),('first_silent',C.POINTER(Silent)),('steady_silent',C.POINTER(Silent)),('first_silent_count',U),('steady_silent_count',U),('silent_index',U),('gates',Gate*32)]+[(n,U)for n in ('magic','generation','id','loops','last_tick')]+[('remaining_q8',I),('running',B),('in_steady',B),('boundary',B),('ended',B),('retired',B),('pending_gate',B),('pending_layers',B),('grouped',B),('wire_ready',B),('next_silent',B)]
def event_key(e):
    if e['type']=='note':return ('n',)+tuple(e[k]for k in ('channel','key','velocity','program','sample','pitch','region','duration'))
    return (e['type'],e['channel'],e.get('controller'),e['value'])
def ce_key(e):
    if e.kind==1:return ('n',e.channel,e.key,e.velocity,e.program,e.sample,e.pitch,e.region,e.duration)
    return ({2:'controller',3:'program',4:'bend'}[e.kind],e.channel,e.controller if e.kind==2 else None,e.program if e.kind==3 else e.value)
def check(lib,raw,record,calls=60000,grouped=False):
    folder=ROOT/f'private/layer_conversion_{record}';ins=json.loads((folder/'instruments.json').read_text())
    t,s,end,_=struct.unpack_from('>4I',raw,record*16);base=s+struct.unpack_from('>I',raw,s+2)[0]
    ppqn,nt,normal,loop=struct.unpack_from('>4H',raw,base);seq=parse_stream(raw,base+normal,end)
    plans=unify(plan_loop_carry(seq,inspect(raw[t:s])));pitches={}
    for plan in (plans['first'],plans['loop']):
        for n in plan['notes']:
            r=plan['regions'][n['region_id']];sm=ins['samples'][n['sample_id']]
            if sm['source_geometry']!=plan['samples'][n['sample_id']]['source_geometry']:raise ValueError('converted sample mismatch')
            pitches[n['region_id'],n['key']]=corrected_pitch(sm['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents'])['register']
    pair=pack(plans,pitches,program_count=len(ins['instruments']),ppqn=ppqn,loop_start_tick=seq['loop_start_tick'],end_tick=seq['end_tick'])
    profile=pair['profile'];regions=(Region*len(profile['regions']))(*[Region(r['program'],r['sample'])for r in profile['regions']]);buffers=[];streams=[];rows=[]
    for name in ('first','steady'):
        buf=(B*len(pair[name])).from_buffer_copy(pair[name]);buffers.append(buf);stream=Stream()
        if lib.sfl_open(C.byref(stream),buf,len(buf),profile['program_count'],profile['sample_count'],regions,len(regions)):raise ValueError('C stream')
        streams.append(stream);rows.append(decode(pair[name],profile=profile)[1])
    segments=[Segment(*x)for x in struct.iter_unpack('>II',raw[base+8:base+normal])];loop_index=(loop-8)//8
    table=(TS*len(segments))(*[TS(x.duration_ticks,x.tempo)for x in segments]);tempo=Tempo()
    initial=segments[0].duration_ticks<<8
    if lib.srwf_source_tempo_init(C.byref(tempo),table,len(table),ppqn,loop_index,0,initial):raise ValueError('tempo')
    pytempo=TempoState(segments,ppqn=ppqn,loop_index=loop_index,current_index=0,remaining_q8=initial)
    if grouped:
        for phase,name in enumerate(('first','steady')):
            original=rows[phase];merged=[];silent=pair[name+'_silent'];j=0
            for i in range(len(original)+1):
                while j<len(silent) and silent[j]['before_event_index']==i:
                    merged.append(dict(silent[j],type='silent'));j+=1
                if i<len(original):merged.append(original[i])
            rows[phase]=merged
    expanded=[];length=seq['end_tick']-seq['loop_start_tick']
    for traversal in range(8):
        for r in rows[0 if traversal==0 else 1]:expanded.append(dict(r,tick=r['tick']+traversal*length))
    events=[];last=0
    for i,r in enumerate(expanded):events.append(Event(str(i),r['tick']-last,r.get('duration')));last=r['tick']
    clock=NoteClock(events,remaining=expanded[0]['tick']<<8);actual=[]
    def on(_,g,ident,e):actual.append(('event',ident,ce_key(e.contents)));return 0
    def off(_,g,ident):actual.append(('off',ident))
    def control(_,g,e):actual.append(('event',None,ce_key(e.contents)));return 0
    def cancel(_,g):actual.append(('cancel',g))
    callbacks=(ON(on),OFF(off),CONTROL(control),CANCEL(cancel));io=IO(None,*callbacks);player=Player();generation=U()
    lib.slc_init(C.byref(player))
    groupbuffers=[(B*len(pair[name+'_groups'])).from_buffer_copy(pair[name+'_groups'])for name in ('first','steady')]
    if grouped:
        silentbuffers=[(Silent*len(pair[name+'_silent']))(*[Silent(x['before_event_index'],x['tick'],x['duration'],x['channel'],x['key'])for x in pair[name+'_silent']])for name in ('first','steady')]
        rc=lib.slc_start_source(C.byref(player),C.byref(streams[0]),C.byref(streams[1]),groupbuffers[0],len(groupbuffers[0]),groupbuffers[1],len(groupbuffers[1]),silentbuffers[0]if len(silentbuffers[0])else None,len(silentbuffers[0]),silentbuffers[1]if len(silentbuffers[1])else None,len(silentbuffers[1]),C.byref(tempo),expanded[0]['tick']<<8,0,io,C.byref(generation))
    else:rc=lib.slc_start(C.byref(player),C.byref(streams[0]),C.byref(streams[1]),C.byref(tempo),expanded[0]['tick']<<8,0,io,C.byref(generation))
    if rc:raise ValueError('clock start')
    issues=offs=0;ident=0;pyident=0;idmap={}
    for call in range(calls):
        actual.clear();old=pytempo.current_increment;step=pytempo.step();expected=[]
        for e in clock.step(old,step['note_path_increment_q8']):
            if e['type']=='off':
                if idmap[e['id']] is not None:expected.append(('off',idmap[e['id']]));offs+=1
            else:
                row=expanded[int(e['tag'])];nid=None
                if row['type'] in ('note','silent'):
                    pyident+=1
                    if row['type']=='silent':idmap[pyident]=None;continue
                    ident+=1;nid=ident;idmap[pyident]=ident
                expected.append(('event',nid,event_key(row)));issues+=1
        rc=lib.slc_step(C.byref(player),generation.value,10000,0)
        if rc:raise ValueError(('C step',record,call,rc))
        # Gate scan slot order differs from Python insertion order; compare the
        # off set, but require all offs before exact wire-order issue callbacks.
        def normalized(log):
            offrows=[x for x in log if x[0]=='off'];evrows=[x for x in log if x[0]!='off']
            if log!=offrows+evrows:raise ValueError('off after event')
            return sorted(offrows)+evrows
        if normalized(actual)!=normalized(expected):raise ValueError(('trace mismatch',record,call,actual,expected))
        cg=sorted((g.id+layer,g.remaining_q8)for g in player.gates if g.active for layer in range(g.layers))
        pg=sorted((idmap[g['id']],g['remaining'])for g in clock.gates if idmap[g['id']] is not None)
        if cg!=pg:raise ValueError(('gate mismatch',record,call))
        if player.tempo.remaining_q8!=pytempo.remaining_q8 or player.tempo.current_index!=pytempo.current_index:raise ValueError('tempo mismatch')
    return dict(record=record,grouped=grouped,eligible_calls=calls,issue_callbacks=issues,gate_off_callbacks=offs,note_loops=player.loops,all_issue_fields_and_gate_states_match=True)
def main():
    raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'clock.so'
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(ROOT/'driver/srwf_layer_stream.c'),str(ROOT/'driver/srwf_source_tempo.c'),str(ROOT/'driver/srwf_layer_clock.c'),'-o',str(path)],check=True)
        lib=C.CDLL(str(path));lib.sfl_open.argtypes=[C.POINTER(Stream),C.POINTER(B),U,H,H,C.POINTER(Region),U]
        lib.srwf_source_tempo_init.argtypes=[C.POINTER(Tempo),C.POINTER(TS)]+[U]*5
        lib.slc_init.argtypes=[C.POINTER(Player)];lib.slc_start.argtypes=[C.POINTER(Player),C.POINTER(Stream),C.POINTER(Stream),C.POINTER(Tempo),U,U,IO,C.POINTER(U)]
        lib.slc_start_source.argtypes=[C.POINTER(Player),C.POINTER(Stream),C.POINTER(Stream),C.POINTER(B),U,C.POINTER(B),U,C.POINTER(Silent),U,C.POINTER(Silent),U,C.POINTER(Tempo),U,U,IO,C.POINTER(U)]
        lib.slc_start_grouped.argtypes=[C.POINTER(Player),C.POINTER(Stream),C.POINTER(Stream),C.POINTER(B),U,C.POINTER(B),U,C.POINTER(Tempo),U,U,IO,C.POINTER(U)]
        lib.slc_step.argtypes=[C.POINTER(Player),U,C.c_uint,C.c_int]
        report=dict(scope='isolated C issue clock vs Python model, explicit synthetic startup, no audio/key-on latency claim',records=[check(lib,raw,r,grouped=g)for r in (31,26)for g in (False,True)])
    (ROOT/'manifests/layer-clock-regression.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
