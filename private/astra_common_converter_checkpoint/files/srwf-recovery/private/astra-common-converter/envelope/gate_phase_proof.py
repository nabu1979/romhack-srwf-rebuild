"""Conditional D2-unreachable bounds, not an automatic fit/acceptance policy.

Proves a minimum source D1 lifetime over explicit possible key scales and any
SCSP clock phase, and a maximum gate lifetime in eligible source service calls.
Their ratio gives the required service/latency contract. No source 88-frame
period or PS nominal60Hz latency is declared universally measured here.
"""
from pathlib import Path
import collections
import hashlib
import json
import math
import struct
import sys

P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path[:0]=[str(ROOT/'srwf-code-recovery/tools'),str(P)]
from common_envelope import _clock_pattern
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from ss_control_analysis import decode_layer
from ss_envelope_plan import source_pitch_register
from ss_reference_envelope import key_scale
from source_bend_state import BendState
from source_tempo_state import increment


def earliest_d1_exit_frames(raw, dl, possible_scales):
    """Strict conservative lower bound including arbitrary scale changes.

    Use the union of every allowed clock pattern and largest increment. This
    includes impossible mixed-scale trajectories, making the bound conservative.
    Initial attack time is discarded; that can only make the bound earlier.
    Source increments are at most8, less than a DL band, so N increments are
    needed before the cache can reach the threshold, plus one transition sample.
    """
    scales=sorted(set(possible_scales))
    if not scales or any(type(s)is not int or not 0<=s<=15 for s in scales):raise ValueError('scales')
    if not 0<=raw<=31 or not 0<=dl<=31:raise ValueError('envelope bound')
    if dl==0:return dict(lower_bound_frames=1,reason='DL0 immediate pre-update transition')
    if raw==0:return dict(lower_bound_frames=None,reason='zero D1 rate never reaches nonzero DL')
    patterns=[_clock_pattern(raw,s) for s in scales]
    period=max(n for n,offsets in patterns)
    union=set()
    for n,offsets in patterns:
        union.update(cycle+off for cycle in range(0,period,n) for off in offsets)
    clocks=sorted(union)
    gap=min(b-a for a,b in zip(clocks,clocks[1:]+[clocks[0]+period]))
    max_increment=max(16>>((32-max(24,min(30,min(31,raw+s))))//2) for s in scales)
    updates=math.ceil(dl*32/max_increment)
    lower=2+(updates-1)*gap
    return dict(lower_bound_frames=lower,lower_bound_seconds=lower/44100,
                possible_scales=scales,union_clock_period=period,
                minimum_possible_update_spacing=gap,maximum_possible_attenuation_increment=max_increment,
                required_attenuation_updates=updates,
                reason='arbitrary allowed scale transitions, fastest union clock and maximum increment; attack omitted')


def gate_contract(duration_ticks,min_increment,d1_lower,latency_frames=0):
    if not 0<=duration_ticks or not 1<=min_increment<=65535 or latency_frames<0:raise ValueError('gate bound')
    calls=max(1,math.ceil((duration_ticks<<8)/min_increment))
    if d1_lower is None:
        return dict(max_gate_source_services=calls,maximum_service_interval_samples_exclusive=None,
                    criterion='D2 unreachable for zero D1R and nonzero DL, independently of gate time')
    maximum=(d1_lower-latency_frames)/calls
    return dict(max_gate_source_services=calls,maximum_service_interval_samples_exclusive=maximum,
                maximum_service_interval_ms_exclusive=maximum/44.1,
                assumed_target_noteoff_minus_noteon_latency_samples=latency_frames,
                criterion=f'{calls} * source_max_service_interval_samples + target_gate_extra_latency_samples < {d1_lower}')


def main():
    raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
    driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
    assert hashlib.sha256(driver).hexdigest()=='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
    rows=[];rr0=[]
    for record in range(65):
        t,s,e,_=struct.unpack_from('>4I',raw,record*16);tone=raw[t:s];bank=inspect(tone)
        base=s+struct.unpack_from('>I',raw,s+2)[0];ppqn,nt,normal,_=struct.unpack_from('>4H',raw,base)
        tempos=list(struct.iter_unpack('>II',raw[base+8:base+normal]));minimum=min(increment(tempo,ppqn)for ticks,tempo in tempos)
        seq=parse_stream(raw,base+normal,e);plans=plan_loop_carry(seq,bank);regions=plans['first']['regions']
        state=BendState([i['pitchbend_range']&15 for i in bank['instruments']]);words=[{0}for _ in range(16)]
        def apply(plan):
            for event in sorted(plan['controls_and_flow'],key=lambda x:x['event_order']):
                channel=event.get('channel',0)
                if event['type']=='program':state.program(channel,event['value'])
                if event['type']=='bend':words[channel].add(state.bend(channel,event['value']))
        apply(plans['first'])
        if plans['loop']:
            apply(plans['loop']);before=(tuple(state.programs),tuple(state.words))
            apply(plans['loop']);assert before==(tuple(state.programs),tuple(state.words))
        notes=collections.defaultdict(list)
        for p in (plans['first'],plans['loop']):
            if p:
                for n in p['notes']:notes[n['region_id'],n['key']].append(n)
        for (rid,key),ns in sorted(notes.items()):
            region=regions[rid];env=decode_layer(tone[region['region_offset']:region['region_offset']+32])['envelope']
            if env['release']==0:
                rr0.append(dict(record=record,region=rid,key=key,loop_mode=region['loop_mode'],pcm_frames=region['pcm_frames'],unity_key=region['unity_key'],minimum_gate_ticks=min(n['duration']for n in ns),maximum_gate_ticks=max(n['duration']for n in ns)))
            if not env['decay1'] or not env['decay_level']:continue
            fields=decode_layer(tone[region['region_offset']:region['region_offset']+32])
            if fields['driver_flags']['software_peg_enabled']or fields['driver_flags']['software_plfo_enabled']or bank['instruments'][region['source_program']]['portamento']:
                rows.append(dict(record=record,region=rid,key=key,status='unmodeled software pitch path'));continue
            bends=set().union(*(words[n['channel']]for n in ns));scales=set()
            for bend in bends:
                pitch=source_pitch_register(driver,key,region['unity_key'],round(region['fine_tune_cents']*256/100),bend)
                scales.add(key_scale(pitch,env['key_rate_scale']))
            # PLFO changes phase increment but not Slot::Octave used for keyEGscale.
            bound=earliest_d1_exit_frames(env['decay1'],env['decay_level'],scales)
            maxgate=max(n['duration']for n in ns)
            contract=gate_contract(maxgate,minimum,bound['lower_bound_frames'])
            comparison=gate_contract(maxgate,minimum,bound['lower_bound_frames'],1470)
            margin=bound['lower_bound_frames']-contract['max_gate_source_services']*88-1470
            rows.append(dict(record=record,region=rid,key=key,source_env=env,
                source_bend_words_considered=sorted(bends),key_scale_scope='all channel words in first+steady fixed-point, including retained words; hardware PLFO does not write Octave',
                source_minimum_note_increment_q8=minimum,maximum_gate_ticks=maxgate,
                source_d1_exit_lower_bound=bound,gate_contract=contract,
                two_nominal_60hz_frames_example=comparison,
                explicit_88sample_service_plus_two_60hz_frame_example=dict(dead_D2_if_contract_holds=margin>0,margin_frames=margin,margin_seconds=margin/44100),
                status='conditional source-phase reachability only; no fit selected'))
    report=dict(scope='Conditional D2 dead-phase analysis, normal source tempo/bend stream; no runtime service period assumption promoted to fact',
        rows=rows,rr_zero_rows=rr0,
        used_region_keys=len(rows),used_regions=len({(r['record'],r['region'])for r in rows}),
        conditional_88sample_2frame_dead_keys=sum(r.get('explicit_88sample_service_plus_two_60hz_frame_example',{}).get('dead_D2_if_contract_holds',False)for r in rows),
        limits=['An unbounded pause, external tempo override, or longer source service gap invalidates a finite gate-time contract.',
                '88sample service and1470sample target extra latency are labeled sensitivity examples, not all-song measurements.',
                'All source channel bend words were conservatively applied to each key, including values outside that note actual gate.',
                'Dead D2 means it cannot be reached before keyoff under the stated contract; release remains the original RR from the current envelope level.',
                'No timing-plan output was replaced. A subsequent D1-as-sustain fitter would still be a provisional shape approximation requiring PS/audio verification.'])
    (P/'gate-phase-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k!='rows'},indent=2))

if __name__=='__main__':main()
