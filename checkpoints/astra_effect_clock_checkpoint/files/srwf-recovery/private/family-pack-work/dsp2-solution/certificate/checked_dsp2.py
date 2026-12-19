"""Fail-closed, bounded fixed-F DSP2 candidate certificate.

No source arrays, PCM, native EON rewrite, universal DSP theorem engine, or
physical timing claim. A certificate is output, never an admission input:
verify_certificate() regenerates all evidence from actual source/score bytes.
All safety checks are explicit and retain their behavior under Python -O.
"""
from __future__ import annotations
import argparse
import collections
import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = next((p for p in HERE.parents if (p/'srwf-code-recovery/tools').is_dir()), None)
if ROOT is None:
    raise RuntimeError('converter/tool source tree unavailable')
CONVERTER = ROOT/'srwf-recovery/private/astra-common-converter'
sys.path[:0] = [str(CONVERTER), str(CONVERTER/'velocity'), str(ROOT/'srwf-code-recovery/tools')]
from common_pipeline import parse_record, reachable, decode_layer, velocity_table
from velocity import driver_v220_velocity
from ss_control_analysis import driver_v220_total_level, midi_pan_to_scsp
from ss_envelope_plan import source_pitch_register
from ss_reference_envelope import key_scale, worst_release_frames
from ps1_analysis_scsp_dsp import fields
from layer_note_stream import pack
from layer_score import decode

POLICY = 'checked_memoryless_dsp_linear_matrix_v1'
SCHEMA = 'fixed-f-dsp2-certificate-v1'
BGM_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
DRIVER_SHA = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
EXB_SHA = 'c26a4bd211dc814e9b3ad865ebfe13df3fe9aafd4870ef14b26d3eb26897189d'
MAX_Q16 = 22860000
REQUIRED_CONTRACT = dict(policy=POLICY, mixer_bank=0, return2_level=7,
    return2_pan=0, host_override_returns_0_through_4=True,
    sequence_volume_max=128, bus2_input_scope='BGM_only',
    order='total_serialized_note_controller_order_v1',
    endpoint_error_samples=4410, timeline='one_global_shift_per_continuous_segment',
    bounded_dispatches='all_score_note_controller_program_bend_and_derived_KOFF',
    clock_domain='original_source_SCSP_EG_and_score_44100Hz_samples',
    external_mixer_program_bank_tempo_volume_changes=False,
    missed_koff=False, unbounded_pause=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def identity(value):
    return sha(canonical(value))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, lo, hi, message):
    require(type(value) is int and lo <= value <= hi, message)
    return value


def default_contract():
    """Explicit opt-in conditions, not evidence that external timing holds."""
    return copy.deepcopy(REQUIRED_CONTRACT)


def _expected_step(**changes):
    # Decoded semantic fields, not original MPRO bytes.
    names = 'tra twt twa xsel ysel ira iwt iwa table mwt mrd ewt ewa adrl frcl shift yrl negb zero bsel nofl coef masa adreb nxadr'
    row = dict.fromkeys(names.split(), 0)
    row.update(changes)
    return row


def check_program(exb):
    require(isinstance(exb, bytes) and len(exb) == 0x540, 'DSP geometry')
    require(sha(exb) == EXB_SHA, 'DSP program/source identity mismatch')
    steps = [fields(struct.unpack_from('>4H', exb, 0x140 + 8*i)) for i in range(128)]
    require([i for i,s in enumerate(steps) if s['ira'] == 34] == [26], 'DSP2 input use/topology')
    require([i for i,s in enumerate(steps) if s['ewt'] and s['ewa'] == 2] == [53], 'DSP2 return use/topology')
    expected = [_expected_step(xsel=1, ysel=1, ira=34, zero=1, coef=14),
                _expected_step(twt=1, twa=124)]
    for i in range(11):
        expected += [_expected_step(tra=124 if i == 0 else 3, ysel=1, zero=1, coef=15),
                     _expected_step(twt=1, twa=3, shift=1)]
    expected += [_expected_step(tra=3, ysel=1, zero=1, coef=16),
                 _expected_step(twt=1, twa=123),
                 _expected_step(tra=123, ysel=1, zero=1, coef=17),
                 _expected_step(ewt=1, ewa=2)]
    require(steps[26:54] == expected, 'DSP2 decoded def-use/topology differs')
    # Pinned driver's SCSP COEF write path shifts signed word by 3.
    coef = [x >> 3 for x in struct.unpack_from('>64h', exb, 0x40)]
    c0, cm, c1, c2 = (coef[i] for i in (14,15,16,17))
    require((c0, cm, c1, c2) == (4095,3727,1966,4095), 'DSP2 coefficient interpretation')
    gain = Fraction(c0,4096)*Fraction(2*cm,4096)**11*Fraction(c1,4096)*Fraction(c2,4096)/16
    def clips(x):
        return exact_transfer(x, coefficients=(c0,cm,c1,c2))[1]
    positive = 0
    for bit in range(19, -1, -1):
        candidate = positive + (1 << bit)
        if candidate <= 524287 and not clips(candidate):
            positive = candidate
    negative = 0
    for bit in range(19, -1, -1):
        candidate = negative + (1 << bit)
        if candidate <= 524288 and not clips(-candidate):
            negative = candidate
    require((-negative, positive) == (-723, 723), 'DSP2 saturation interval')
    return dict(exb_sha256=sha(exb), mpro_sha256=sha(exb[0x140:]),
        coefficients_sha256=sha(exb[0x40:0xc0]), decoded_path_sha256=identity(expected),
        memoryless_def_use_checked=True, input_bus=2, output_return=2,
        unsaturated_interval=[-negative,positive], gain_numerator=gain.numerator,
        gain_denominator=gain.denominator), gain


def exact_transfer(mixs2, *, coefficients=(4095,3727,1966,4095)):
    integer(mixs2, -524288, 524287, 'signed20 MIXS2 range')
    c0,cm,c1,c2 = coefficients
    clipped = False
    def sat(x):
        nonlocal clipped
        if not -0x800000 <= x <= 0x7fffff:
            clipped = True
        return max(-0x800000, min(0x7fffff, x))
    x = sat((mixs2*16*c0) >> 12)
    for _ in range(11):
        x = sat(2*((x*cm) >> 12))
    x = sat((x*c1) >> 12)
    x = sat((x*c2) >> 12)
    return x >> 8, clipped


def _profile_rows(source, plans):
    indices = []
    rows = []
    waves = {'sawtooth':0,'square':1,'triangle':2,'noise':3}
    for r in plans['first']['regions']:
        z = decode_layer(source['tone'][r['region_offset']:r['region_offset']+32])
        ins = source['bank']['instruments'][r['source_program']]
        v = z['velocity_table_index']
        if v not in indices:
            indices.append(v)
        l = z['hardware_lfo']
        packed = (int(z['driver_flags']['hardware_lfo_modulation_wheel_gate']) |
            waves[l['pitch_wave']]<<1 | waves[l['amp_wave']]<<3 |
            l['amp_depth_code']<<5 | l['pitch_depth_code']<<8 | l['frequency_code']<<11)
        rows.append([r['source_program'],r['sample_id'],r['key_low'],r['key_high'],
            z['total_level'],z['routing']['direct_pan'],z['routing']['direct_level'],
            indices.index(v),ins['volume_bias'],packed])
    return rows


def check_streams(source, plans, artifacts):
    """Repack actual score with its explicit per-key target pitches.

    Pitch/sample/envelope fidelity remains its existing gate. This check proves
    total source note/controller order, durations, groups and mapping were not
    changed by the DSP2 backend; it binds exact supplied runtime stream bytes.
    """
    require(type(artifacts) is dict, 'runtime artifacts required')
    names = ('first.sfsc','steady.sfsc','first.groups','steady.groups','profile.c')
    require(all(isinstance(artifacts.get(n), bytes) for n in names), 'runtime stream/profile artifacts missing')
    stream_profile = dict(program_count=len(source['bank']['instruments']),
        sample_count=len(plans['first']['samples']),
        regions=[dict(program=r['source_program'],sample=r['sample_id']) for r in plans['first']['regions']])
    pitches = {}
    for name in ('first','steady'):
        header, rows = decode(artifacts[name+'.sfsc'], profile=stream_profile)
        require(header == dict(ppqn=source['ppqn'],loop_start_tick=source['sequence']['loop_start_tick'],end_tick=source['sequence']['end_tick']), 'stream loop/header differs')
        for row in rows:
            if row['type'] == 'note':
                key = (row['region'],row['key'])
                require(key not in pitches or pitches[key] == row['pitch'], 'per-key pitch identity changes within score')
                pitches[key] = row['pitch']
    pair = pack(plans,pitches,program_count=len(source['bank']['instruments']),
        ppqn=source['ppqn'],loop_start_tick=source['sequence']['loop_start_tick'],end_tick=source['sequence']['end_tick'])
    for name in ('first','steady'):
        require(pair[name] == artifacts[name+'.sfsc'], 'stream source score/total order differs: '+name)
        require(pair[name+'_groups'] == artifacts[name+'.groups'], 'stream layer groups differ: '+name)
    # Bind actual C profile volume-critical arrays, not merely parallel JSON.
    try:
        text = artifacts['profile.c'].decode('ascii')
    except UnicodeError as exc:
        raise ValueError('runtime profile ASCII') from exc
    # Generated profile is a deliberately small data-only language. Reject
    # preprocessor aliases, duplicate definitions, alternate pointers and extra
    # executable C rather than guessing which volume table the compiler uses.
    array=r'(\{[0-9{},\s-]+\})'
    grammar=(r'#include "srwf_layer_profile.h"\n/\*[^*]*\*/\n'
        r'static const struct slp_region regions\[(\d+)\] = '+array+r';\n'
        r'static const struct slp_keyfit keys\[(\d+)\] = '+array+r';\n'
        r'static const struct slp_bend bends\[(\d+)\] = '+array+r';\n'
        r'static const uint8_t velocity\[(\d+)\]\[128\] = '+array+r';\n'
        r'static const uint8_t ranges\[(\d+)\] = '+array+r';\n'
        r'const struct slp_profile record'+str(source['record'])+r'_profile=\{regions,keys,bends,velocity,ranges,([0-9,]+)\};\n')
    parsed=re.fullmatch(grammar,text)
    require(parsed is not None,'runtime profile data-only grammar/pointer binding differs')
    counts=[int(parsed.group(i)) for i in (1,3,5,7,9)]
    tables=[json.loads(parsed.group(i).replace('{','[').replace('}',']')) for i in (2,4,6,8,10)]
    require(counts==[len(table) for table in tables] and [int(x) for x in parsed.group(11).split(',')]==counts, 'runtime profile table counts/pointer binding differs')
    require(all(len(row)==128 for row in tables[3]),'runtime velocity table shape')
    match = re.search(r'static const struct slp_region regions\[(\d+)\] = (\{[^;]+\});',text)
    require(match is not None, 'runtime profile region array absent/ambiguous')
    require(text.count('static const struct slp_region regions[') == 1, 'runtime profile region array repeated')
    rows = json.loads(match.group(2).replace('{','[').replace('}',']'))
    require(int(match.group(1)) == len(rows) and rows == _profile_rows(source,plans), 'runtime profile source rows differ')
    def c_array(typ,name):
        pattern=r'static const '+re.escape(typ)+' '+name+r'((?:\[\d+\])+)' + r' = (\{[^;]+\});'
        matches=list(re.finditer(pattern,text))
        require(len(matches)==1,'runtime profile '+name+' array absent/ambiguous')
        return json.loads(matches[0].group(2).replace('{','[').replace('}',']'))
    indices=[]
    for r in plans['first']['regions']:
        z=decode_layer(source['tone'][r['region_offset']:r['region_offset']+32])
        if z['velocity_table_index'] not in indices:
            indices.append(z['velocity_table_index'])
    expected_velocity=[[driver_v220_velocity(v,*velocity_table(source['tone'],i)) for v in range(128)] for i in indices]
    require(c_array('uint8_t','velocity')==expected_velocity,'runtime profile velocity table differs')
    require(c_array('uint8_t','ranges')==[i['pitchbend_range'] for i in source['bank']['instruments']], 'runtime profile bend ranges differ')
    return {name:dict(bytes=len(data),sha256=sha(data)) for name,data in sorted(artifacts.items())}


def _nominal_state_and_notes(source, plans, routes, target, spt, jitter):
    period = source['sequence']['end_tick']-source['sequence']['loop_start_tick']
    state = [dict(volume=127,expression=127,combined=127,pan=None,program=0,bend=64,wheel=0) for _ in range(16)]
    notes, controls, ends = [], [], []
    serial = 0
    # One extra control traversal supplies every late sixth-traversal tail.
    # The lifetime lemma below guarantees no still-later control is needed.
    for cycle in range(7):
        p = plans['first' if cycle == 0 else 'loop']
        require(p is not None, 'finite loop required')
        timeline = [(e['event_order'],0,e) for e in p['controls_and_flow']] + [(n['event_order'],1,n) for n in p['notes']]
        lasttick = -1
        seen = {}
        for order,kind,e in sorted(timeline,key=lambda item:item[:2]):
            serial += 1
            tick = integer(e['tick'],0,source['sequence']['end_tick'],'score tick')
            require(tick >= lasttick, 'source event order not chronological')
            lasttick = tick
            if order in seen:
                prev = seen[order]
                require(kind == 1 and prev['kind'] == 1 and e['tick'] == prev['tick'], 'control/note order collision')
            else:
                seen[order] = dict(kind=kind,tick=tick)
            ch = e.get('channel')
            if ch is None:
                require(not kind and e['type'] in ('loop_start','loop_end','rest','counted_reference','duration_extension'), 'unsupported score flow')
                continue
            integer(ch,0,15,'score channel')
            c = state[ch]
            if not kind:
                ty = e['type']
                value = integer(e.get('value'),0,127,'source control value')
                if ty == 'program':
                    if value < len(source['bank']['instruments']):
                        c['program'] = value
                elif ty == 'bend':
                    c['bend'] = value
                elif ty == 'controller':
                    cc = e['controller']
                    if cc in (7,11):
                        c['volume' if cc == 7 else 'expression'] = value
                        c['combined'] = c['volume']*c['expression'] >> 7
                        controls.append(dict(serial=serial,channel=ch,tick=tick+cycle*period,combined=c['combined']))
                    elif cc == 10:
                        c['pan'] = midi_pan_to_scsp(value)
                    elif cc == 1:
                        c['wheel'] = value
                    elif cc in (0,32):
                        require(value == 0, 'nonzero source bank control')
                    else:
                        require(cc in (5,6,98,99), 'unreviewed source controller')
                else:
                    raise ValueError('unsupported channel control')
            elif e['region_id'] in target and cycle < 6:
                rid=e['region_id'];r=p['regions'][rid];z=routes[rid]
                require(e['program']==c['program']==r['source_program'] and e['bank']==0,'source program/order mismatch')
                duration=integer(e['duration'],1,0x7fffff,'finite note/KOFF duration')
                pan=z['routing']['direct_pan'] if c['pan'] is None else c['pan']
                rate=z['envelope']['release'];tail=worst_release_frames(0,0,rate)
                require(tail is not None, 'infinite release')
                notes.append(dict(region=rid,channel=ch,key=e['key'],velocity=e['velocity'],
                    cycle=cycle,tick=tick+cycle*period,end_tick=tick+cycle*period+duration,
                    serial=serial,combined=c['combined'],pan=pan,release_rate=rate,release_full_bound=tail))
        ends.append(copy.deepcopy(state))
    require(all(end==ends[1] for end in ends[2:]), 'repeated loop control-state fixed point differs')
    # A stronger separately computed routing-state check; do not reinterpret
    # the old probe's CC-only fixed point as this complete selected field set.
    checked_fields = sorted(state[0])
    maximum_lifetime=max(_ceil((n['end_tick']-n['tick'])*spt)+n['release_full_bound']+2*jitter for n in notes)
    require(maximum_lifetime < period*spt, 'gate+release+two-sided timing error spans loop')
    for rid in target:
        pans={n['pan'] for n in notes if n['region']==rid}
        require(len(pans)==1, 'region has varying effective onset pan')
        channels={n['channel'] for n in notes if n['region']==rid}
        for ph in ('first','loop'):
            for e in plans[ph]['controls_and_flow']:
                if e.get('channel') in channels and e['type']=='controller' and e['controller']==10:
                    require(midi_pan_to_scsp(e['value']) in pans, 'affected live/tail pan can change')
    return notes,controls,dict(first_plus_steady_traversals=6,
        fixed_point_fields=checked_fields, loop_fixed_point_after_first_steady=True,
        maximum_gate_release_2jitter_samples=maximum_lifetime,
        loop_samples_numerator=(period*spt).numerator,loop_samples_denominator=(period*spt).denominator)


def _ceil(x):
    return -(-x.numerator//x.denominator) if isinstance(x,Fraction) else int(x)


def _voice_bound(tl, env, send):
    a=min(1023,tl*4+env)
    shift=(a>>6)+7
    return ((32768*((a&63)^127)+(1<<shift)-1)>>shift)*send


def interval_bound(source, plans, routes, target, *, jitter=4410):
    integer(jitter,0,4410,'endpoint error contract')
    tempos=source['tempos']
    require(bool(tempos) and len({tempo for _,tempo in tempos})==1,'constant source tempo required')
    spt=Fraction(tempos[0][1]*44100,source['ppqn']*1000000)
    notes,controls,loop=_nominal_state_and_notes(source,plans,routes,target,spt,jitter)
    changes=collections.defaultdict(int)
    states=collections.defaultdict(set)
    for n in notes:
        rid=n['region'];r=plans['first']['regions'][rid];z=routes[rid]
        last=Fraction(n['end_tick'])+Fraction(n['release_full_bound']+2*jitter,1)/spt
        # Total serialized order is critical: a preceding high CC cannot move
        # after this onset. Every controller dispatch has the SAME global
        # timeline +/-jitter bound as note/KOFF endpoints, so a nominal CC
        # beyond end+tail+2jitter cannot move into this release. Total order
        # ALONE would not establish this cutoff. Both conditions are required.
        values=[c['combined'] for c in controls if c['channel']==n['channel'] and c['serial']>n['serial'] and c['tick']<=last]
        combined=max([n['combined'],*values])
        vel=driver_v220_velocity(n['velocity'],*velocity_table(source['tone'],z['velocity_table_index']))
        tl=driver_v220_total_level(vel,z['total_level'],source['bank']['instruments'][r['source_program']]['volume_bias'],combined)['scsp_total_level']
        send=16>>(7-z['routing']['effect_input_mix_level'])
        on=max(0,(n['tick']*spt).__floor__()-jitter)
        off=_ceil(n['end_tick']*spt)+jitter
        pk=_voice_bound(tl,0,send)
        changes[on]+=pk
        spacing=128 if n['release_rate']==12 else 16
        previous=pk
        # env >= floor(age/spacing)-1, zero once env >= 961, including an
        # extra full clock gap for source RunEG/fetch ordering.
        for env in range(1,962):
            at=off+(env+1)*spacing
            if at>=off+n['release_full_bound']:
                break
            value=0 if env>=961 else _voice_bound(tl,env,send)
            if value!=previous:
                changes[at]+=value-previous
                previous=value
        changes[off+n['release_full_bound']]-=previous
        states[rid].add((n['velocity'],combined,tl,pk))
    period=source['sequence']['end_tick']-source['sequence']['loop_start_tick']
    windows=[]
    for cycle in range(6):
        a=0 if cycle==0 else ((source['sequence']['loop_start_tick']+cycle*period)*spt).__floor__()
        b=_ceil((source['sequence']['end_tick']+cycle*period)*spt)
        windows.append((a,b))
    bounds=[0]*6;current=maximum=0;atmax=0
    # Boundary events ensure windows containing no note transition are included.
    for a,b in windows:
        changes[a]+=0;changes[b]+=0
    for at,delta in sorted(changes.items()):
        current+=delta
        require(current>=0,'internal interval accounting underflow')
        if current>maximum:
            maximum=current;atmax=at
        for cycle,(a,b) in enumerate(windows):
            if a<=at<b:
                bounds[cycle]=max(bounds[cycle],current)
    require(current==0,'internal interval accounting remainder')
    require(maximum<=723,'DSP2 conservative full-signed16 input reaches saturation')
    require(all(value==bounds[1] for value in bounds[2:]),'steady interval envelope not periodic')
    return dict(raw_sample_bound=[-32768,32767],endpoint_error_samples=jitter,
        maximum_mixs2_absolute_bound=maximum,margin_to_unsaturated_limit=723-maximum,
        maxima_by_first_then_five_steady=bounds,maximum_at_sample=atmax,
        total_bus2_layer_notes=len(notes),region_note_bounds={str(r):[list(x) for x in sorted(states[r])] for r in sorted(target)},
        effective_pan={str(r):next(n['pan'] for n in notes if n['region']==r) for r in sorted(target)},
        samples_per_tick_numerator=spt.numerator,samples_per_tick_denominator=spt.denominator,
        loop=loop,period_ticks=period)


def _pan_coefficients(level,pan):
    require(type(level) is int and 0<=level<=7 and type(pan) is int and 0<=pan<=31,'matrix routing')
    base=Fraction(1,1<<(7-level)) if level else Fraction(0)
    quiet=base/Fraction(1<<((pan&15)//2))
    if pan&1:
        quiet*=Fraction(3,4)
    if pan&15==15:
        quiet=Fraction(0)
    return (base,quiet) if pan&16 else (quiet,base)


def generate_entries(plans,routes,target,gain,bound):
    entries=[];maximum=0
    for rid,r in enumerate(plans['first']['regions']):
        if rid not in target:
            entries.append(dict(left_q16=0,right_q16=0,active=0,expected_pan=0,minimum_tl=0))
            continue
        routing=routes[rid]['routing'];pan=bound['effective_pan'][str(rid)]
        direct=_pan_coefficients(routing['direct_level'],pan)
        returns=_pan_coefficients(7,0)
        send=16>>(7-routing['effect_input_mix_level'])
        q=[round((d+send*gain*w)*65536) for d,w in zip(direct,returns)]
        minimum=min(row[2] for row in bound['region_note_bounds'][str(rid)])
        require(all(0<=c<=MAX_Q16 for c in q),'matrix Q16 arithmetic/headroom domain')
        attenuation=minimum*4;den=127<<((attenuation>>6)+2);mantissa=(attenuation&63)^127
        peak=max((mantissa*c+den//2)//den for c in q)
        require(peak<=16383,'matrix native gain headroom exceeded')
        require(127*max(q)+(127<<17)//2<2**32,'matrix unsigned32 intermediate overflow')
        maximum=max(maximum,peak)
        entries.append(dict(left_q16=q[0],right_q16=q[1],active=1,expected_pan=pan,minimum_tl=minimum))
    return entries,maximum


def certify(raw_bgm, driver, record, *, policy=None, contract=None, plans=None,
            profile_rows=None, artifacts=None):
    require(policy==POLICY,'explicit DSP2 candidate policy required')
    require(type(contract) is dict and canonical(contract)==canonical(REQUIRED_CONTRACT),'unsupported DSP2 mixer/control/order/timing contract')
    require(isinstance(raw_bgm,bytes) and sha(raw_bgm)==BGM_SHA,'source BGM identity mismatch')
    require(isinstance(driver,bytes) and sha(driver)==DRIVER_SHA,'source driver identity mismatch')
    integer(record,0,64,'F registration')
    source=parse_record(raw_bgm,driver,record)
    program,gain=check_program(source['effects'])
    expected=reachable(source['plans'])
    require(plans is not None and canonical(plans)==canonical(expected),'transformed source score/loop/region mapping differs')
    require(profile_rows is not None and canonical(profile_rows)==canonical(_profile_rows(source,plans)),'runtime profile source rows differ')
    artifact_identity=check_streams(source,plans,artifacts)
    routes={rid:decode_layer(source['tone'][r['region_offset']:r['region_offset']+32]) for rid,r in enumerate(plans['first']['regions'])}
    target={rid for rid,z in routes.items() if z['routing']['effect_input_select']==2 and z['routing']['effect_input_mix_level']}
    require(bool(target),'no live DSP2 regions')
    bend_checks={}
    for rid in sorted(target):
        r=plans['first']['regions'][rid];z=routes[rid];env=z['envelope'];ins=source['bank']['instruments'][r['source_program']]
        raw=source['tone'][r['region_offset']:r['region_offset']+32]
        require(not z['driver_flags']['software_peg_enabled'] and not z['driver_flags']['software_plfo_enabled'] and ins['portamento']==0,'DSP2 unsupported pitch side effect')
        require(not env['hold'] and not env['loop_start_link'] and env['release'] in (12,18),'DSP2 unsupported release topology')
        require(not int.from_bytes(raw[12:14],'big')&0x8000 and raw[14]&0x7f==0,'DSP2 envelope bypass/direct flag')
        require(z['routing']['effect_input_mix_level'] in (4,7),'DSP2 unreviewed send scale')
        keys={n['key'] for ph in ('first','loop') for n in plans[ph]['notes'] if n['region_id']==rid}
        range_=24 if ins['pitchbend_range']==13 else ins['pitchbend_range']
        integer(range_,0,24,'source compressed bend range')
        scales={key_scale(source_pitch_register(driver,k,r['unity_key'],round(r['fine_tune_cents']*256/100),(b-64)*4*range_),env['key_rate_scale']) for k in keys for b in range(128)}
        require(scales=={0},'DSP2 key-EG scale changes over legal bend domain')
        bend_checks[str(rid)]=dict(keys=len(keys),compressed_bends_per_key=128,scales=[0])
    # Refuse other live buses except the already separate legacy bus1 path.
    reads={s['ira']-32 for s in (fields(struct.unpack_from('>4H',source['effects'],0x140+8*i)) for i in range(128)) if 32<=s['ira']<48}
    require(all(not z['routing']['effect_input_mix_level'] or z['routing']['effect_input_select'] not in reads or z['routing']['effect_input_select'] in (1,2) for z in routes.values()),'unreviewed additional live DSP input')
    bound=interval_bound(source,plans,routes,target,jitter=contract['endpoint_error_samples'])
    entries,maximum=generate_entries(plans,routes,target,gain,bound)
    mix,vel=struct.unpack_from('>2H',source['tone'])
    require(vel-mix>=18,'source mixer table missing')
    region_map=[dict(runtime_region=rid,source_region=r.get('source_region_id',rid),source_program=r['source_program'],source_region_offset=r['region_offset']) for rid,r in enumerate(plans['first']['regions'])]
    dependency_paths = {
        'checker': HERE/'checked_dsp2.py',
        'common_pipeline': CONVERTER/'common_pipeline.py',
        'velocity': CONVERTER/'velocity/velocity.py',
    }
    for name in ('ss_analysis_tones','ss_analysis_sequences','ss_layer_plan',
                 'layer_loop_profile','layer_note_stream','layer_score',
                 'ss_control_analysis','ss_envelope_plan','ss_reference_envelope',
                 'ps1_analysis_scsp_dsp'):
        dependency_paths[name]=ROOT/'srwf-code-recovery/tools'/f'{name}.py'
    dependencies={name:sha(path.read_bytes()) for name,path in sorted(dependency_paths.items())}
    report=dict(schema=SCHEMA,policy=POLICY,runtime_policy=1,checker_dependencies_sha256=dependencies,
        status='CHECKED_CONDITIONAL_FIXED_F_CANDIDATE_NOT_AUDIO_OR_CANONICAL_ACCEPTANCE',
        record=record,source_bgm_sha256=sha(raw_bgm),source_driver_sha256=sha(driver),
        source_tone_sha256=sha(source['tone']),source_sequence_sha256=sha(raw_bgm[struct.unpack_from('>I',raw_bgm,16*record+4)[0]:struct.unpack_from('>I',raw_bgm,16*record+8)[0]]),
        source_score_sha256=identity(source['sequence']),transformed_plans_sha256=identity(plans),
        profile_rows_sha256=identity(profile_rows),region_map_sha256=identity(region_map),region_map=region_map,
        mixer=dict(selected_bank=0,source_mixer_table_sha256=sha(source['tone'][mix:mix+18]),
            source_mixer_set_sha256=sha(source['tone'][mix:vel]),return2_word=224,contract_sha256=identity(contract)),
        contract=copy.deepcopy(contract),program=program,all_legal_bend_EG_scales=bend_checks,
        bound=bound,entries=entries,entry_count=len(entries),max_native_voice_volume=maximum,
        runtime_artifacts=artifact_identity,unchanged_resources=dict(additional_voices=0,additional_adpcm_bytes=0,additional_spu_work_ram=0),
        headroom_proof=dict(attenuation_domain='TL*4+ALFO, clamped at1023',
            minimum_tl_per_region=True,monotone_in_attenuation=True,
            alfo_attenuation_range=[0,254],master_component_range=[0,127],
            q16_coefficient_limit=MAX_Q16,unsigned_intermediate_bits=32,
            max_native_voice_volume=maximum,spu_voice_limit=16383),
        external_preconditions_not_proven=['physical all-score-dispatch and KOFF timing-error bound',
            'source hardware execution order beyond pinned static queue/FIFO model',
            'absence of external SFX/mixer/program/tempo/volume injection'],
        limits=['Conditional total-order/timing contract, not physical source clock proof',
            'Fixed F source/program/mixer only; no externally injected controls or SFX on bus2',
            'Continuous gain matrix omits source per-slot quantization, DSP floors and one-sample wet latency',
            'No target mixed-output headroom, envelope fidelity, SE coexistence, listening or default admission claim'])
    report['certificate_sha256']=identity(report)
    return report


def verify_certificate(certificate, raw_bgm, driver, record, **kwargs):
    rebuilt=certify(raw_bgm,driver,record,**kwargs)
    require(canonical(certificate)==canonical(rebuilt),'certificate contents/identity mismatch')
    return rebuilt


def emit_c(certificate, raw_bgm, driver, record, *, symbol='record_effect', **verification_inputs):
    # Never emit from a claimed success flag, digest alone or loaded JSON.
    # Recompute against actual sources/score/profile first, even after rehashing.
    certificate=verify_certificate(certificate,raw_bgm,driver,record,**verification_inputs)
    require(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',symbol) is not None,'sidecar C symbol')
    require(certificate.get('schema')==SCHEMA and certificate.get('policy')==POLICY and certificate.get('runtime_policy')==1,'sidecar schema/policy')
    body={k:v for k,v in certificate.items() if k!='certificate_sha256'}
    require(identity(body)==certificate.get('certificate_sha256'),'sidecar certificate identity')
    entries=certificate['entries']
    require(len(entries)==certificate['entry_count'],'sidecar entry count')
    rows=[]
    for e in entries:
        for field in ('left_q16','right_q16'):
            integer(e[field],0,MAX_Q16,'sidecar coefficient')
        integer(e['active'],0,1,'sidecar active');integer(e['expected_pan'],0,31,'sidecar pan');integer(e['minimum_tl'],0,255,'sidecar minimum TL')
        require(e['active'] or all(v==0 for v in e.values()),'inactive sidecar row not zero')
        rows.append('  {'+','.join(str(e[k]) for k in ('left_q16','right_q16','active','expected_pan','minimum_tl'))+'}')
    return ('#include "layer_profile_v2.h"\n'
        '/* Private generated DSP2 matrix; bind with exact checked score/profile.\n'
        ' * Certificate '+certificate['certificate_sha256']+'\n'
        ' * MPRO '+certificate['program']['mpro_sha256']+'\n'
        ' * Plans '+certificate['transformed_plans_sha256']+'\n'
        ' * Profile '+certificate['runtime_artifacts']['profile.c']['sha256']+' */\n'
        'static const struct slp2_effect_entry '+symbol+'_entries['+str(len(entries))+'] = {\n'+',\n'.join(rows)+'\n};\n'
        'const struct slp2_effect '+symbol+' = {'+symbol+'_entries,'+str(len(entries))+',SLP2_EFFECT_LINEAR_MATRIX_V1};\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bgm',type=Path,required=True);parser.add_argument('--driver',type=Path,required=True)
    parser.add_argument('--record',type=int,required=True);parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--contract',type=Path,required=True);parser.add_argument('--policy',required=True,choices=(POLICY,))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve()
    require('private' in out.parts,'generated certificate output must remain private')
    require(not out.exists(),'new certificate output directory required')
    source=parse_record(args.bgm.read_bytes(),args.driver.read_bytes(),args.record)
    plans=json.loads((args.cache/'shared-plans.json').read_text())
    artifact_names=('first.sfsc','steady.sfsc','first.groups','steady.groups','profile.c')
    artifacts={name:(args.cache/name).read_bytes() for name in artifact_names}
    report=certify(args.bgm.read_bytes(),args.driver.read_bytes(),args.record,policy=args.policy,
        contract=json.loads(args.contract.read_text()),plans=plans,profile_rows=_profile_rows(source,plans),artifacts=artifacts)
    out.mkdir(parents=True)
    (out/'certificate.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'effect-sidecar.c').write_text(emit_c(report,args.bgm.read_bytes(),args.driver.read_bytes(),args.record,symbol='record'+str(args.record)+'_effect',policy=args.policy,contract=json.loads(args.contract.read_text()),plans=plans,profile_rows=_profile_rows(source,plans),artifacts=artifacts))
    print(json.dumps(dict(status=report['status'],certificate_sha256=report['certificate_sha256'],bound=report['bound']['maximum_mixs2_absolute_bound'],max_native_voice_volume=report['max_native_voice_volume'])))

if __name__=='__main__':
    main()
