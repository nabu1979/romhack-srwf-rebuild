"""Conservative BGM-only DSP2 input bound with explicit timing conditions.
Never claims original/target physical scheduling from nominal score time.
Only derives aggregate metadata; source note/sample arrays remain private.
"""
from pathlib import Path
import sys,json,math,collections,numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path[:0]=[str(ROOT/'srwf-recovery/private/astra-common-converter'),str(ROOT/'srwf-recovery/private/astra-common-converter/velocity')]
from common_pipeline import parse_record,decode_layer,velocity_table
from velocity import driver_v220_velocity
from ss_control_analysis import driver_v220_total_level
from ss_envelope_plan import source_pitch_register
from ss_reference_envelope import key_scale,worst_release_frames
I=ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files'
driver=(I/'SDDRVS.TSK').read_bytes();d=parse_record((I/'BGM.BIN').read_bytes(),driver,10)
seq=d['sequence'];period=seq['end_tick']-seq['loop_start_tick'];assert period==88320
assert len(set(tempo for _,tempo in d['tempos']))==1
samples_per_tick=d['tempos'][0][1]*44100/(d['ppqn']*1e6)
regions=d['plans']['first']['regions'];routes={rid:decode_layer(d['tone'][r['region_offset']:r['region_offset']+32]) for rid,r in enumerate(regions)}
target={rid for rid,z in routes.items()if z['routing']['effect_input_select']==2 and z['routing']['effect_input_mix_level']}
assert target=={11,16,17}
# Verify release scale0 for every legal compressed bend word of every used key,
# broader than reachable bend history. Hardware PLFO does not write Octave.
scales={};sample_bounds={}
for rid in target:
 r=regions[rid];z=routes[rid];ins=d['bank']['instruments'][r['source_program']]
 assert not z['driver_flags']['software_peg_enabled'] and not z['driver_flags']['software_plfo_enabled'] and ins['portamento']==0
 assert not z['envelope']['hold'] and not z['envelope']['loop_start_link']
 raw_layer=d['tone'][r['region_offset']:r['region_offset']+32]
 assert not (int.from_bytes(raw_layer[12:14],'big') & 0x8000), 'source EG bypass'
 assert raw_layer[14] & 0x7f == 0, 'unreviewed source direct/bypass flags'
 keys={n['key'] for ph in ('first','loop')for n in d['plans'][ph]['notes']if n['region_id']==rid}
 range_=24 if ins['pitchbend_range']==13 else ins['pitchbend_range'];assert 0<=range_<=24
 vals={key_scale(source_pitch_register(driver,k,r['unity_key'],round(r['fine_tune_cents']*256/100),(b-64)*4*range_),z['envelope']['key_rate_scale'])for k in keys for b in range(128)}
 assert vals=={0};scales[rid]=[0]
 a=r['sample_relative_offset'];raw=np.frombuffer(d['tone'][a:a+r['pcm_bytes']+2],dtype=np.int8).astype(np.int64)*256
 sample_bounds[rid]=dict(guard_samples=2,exact_raw_min=int(raw.min()),exact_raw_max=int(raw.max()),unconditional_int16_range=[-32768,32767])
# Six traversals, with state carried over loop boundaries. Check end fixed point.
state=[dict(volume=127,expression=127,combined=127)for _ in range(16)];notes=[];controls=[];ends=[]
for cycle in range(6):
 phase='first' if cycle==0 else 'loop';plan=d['plans'][phase];offset=cycle*period
 timeline=[(e['event_order'],0,e)for e in plan['controls_and_flow']]+[(n['event_order'],1,n)for n in plan['notes']]
 for _,kind,e in sorted(timeline,key=lambda v:(v[0],v[1])):
  ch=e.get('channel');
  if ch is None:continue
  c=state[ch]
  if not kind:
   if e['type']=='controller'and e['controller']in(7,11):
    c['volume'if e['controller']==7 else'expression']=e['value'];c['combined']=c['volume']*c['expression']>>7
    controls.append(dict(channel=ch,tick=e['tick']+offset,combined=c['combined']))
  elif e['region_id']in target:
   rid=e['region_id'];r=regions[rid];z=routes[rid];env=z['envelope'];rate=env['release'];assert rate in (12,18)
   notes.append(dict(region=rid,channel=ch,key=e['key'],velocity=e['velocity'],cycle=cycle,tick=e['tick']+offset,end_tick=e['tick']+offset+e['duration'],combined=c['combined'],release_rate=rate,release_full_bound=worst_release_frames(0,0,rate)))
 ends.append(tuple((c['volume'],c['expression'],c['combined'])for c in state))
assert all(e==ends[1]for e in ends[2:])
# No bus2 note/tail spans the entire loop. Once source channel fixed point is
# proved, testing every boundary in cycles1..5 covers its periodically identical
# infinite continuation under the stated uniform endpoint jitter contract.
assert max(n['release_full_bound']for n in notes)<period*samples_per_tick

def gains_at(n, extra):
 rid=n['region'];r=regions[rid];z=routes[rid];last=n['end_tick']+ (n['release_full_bound']+2*extra)/samples_per_tick
 future=[c['combined']for c in controls if c['channel']==n['channel']and n['tick']<=c['tick']<=last]
 combined=max([n['combined'],*future])
 v=driver_v220_velocity(n['velocity'],*velocity_table(d['tone'],z['velocity_table_index']))
 tl=driver_v220_total_level(v,z['total_level'],d['bank']['instruments'][r['source_program']]['volume_bias'],combined)['scsp_total_level']
 return combined,tl

def calculate(extra, exact_sample=False):
 length=math.ceil((seq['end_tick']+5*period)*samples_per_tick)+200000+extra
 bound=np.zeros(length,dtype=np.int32);active=np.zeros(length,dtype=np.int16);rows=[]
 for n in notes:
  rid=n['region'];z=routes[rid];combined,tl=gains_at(n,extra);send=16>>(7-z['routing']['effect_input_mix_level'])
  on=max(0,math.floor(n['tick']*samples_per_tick)-extra)
  off=math.ceil(n['end_tick']*samples_per_tick)+extra
  tail=n['release_full_bound'];end=min(length,off+tail)
  # Minimum release increase from 0, any clock phase. Rate12 and18 have
  # constant increments1 and maximum clock gaps128/16. One extra full gap
  # discarded. Nonzero source decay and attack attenuation are ignored.
  spacing=128 if n['release_rate']==12 else 16
  age=np.arange(end-off,dtype=np.int64);env=np.maximum(0,age//spacing-1)
  env=np.minimum(1023,env);atten=np.minimum(1023,tl*4+env)
  negmag=-sample_bounds[rid]['exact_raw_min'] if exact_sample else 32768
  # Arithmetic right shift of a negative product = negative ceil division.
  numerator=negmag*((atten&63)^127);shift=(atten>>6)+7
  wet=((numerator+(1<<shift)-1)>>shift)*send
  # At full attenuation WFAllowAccess is off; sample path is zero. Use an
  # extra sample to cover pre-update WFAllowAccess and RunEG ordering.
  wet[env>=961]=0
  pre_atten=tl*4;pk=((negmag*((pre_atten&63)^127)+(1<<((pre_atten>>6)+7))-1)>>((pre_atten>>6)+7))*send
  bound[on:off]+=pk;bound[off:end]+=wet.astype(np.int32);active[on:end]+=1
  rows.append(dict(region=rid,cycle=n['cycle'],velocity=n['velocity'],combined_bound=combined,total_level_lower=tl,per_voice_input_abs_bound=int(pk),note_gate_start=on,note_gate_end=off))
 at=int(np.argmax(bound));maximum=int(bound[at]);percycle=[]
 for cycle in range(6):
  a=0 if cycle==0 else math.floor((seq['loop_start_tick']+cycle*period)*samples_per_tick)
  b=min(length,math.ceil((seq['end_tick']+cycle*period)*samples_per_tick));percycle.append(int(bound[a:b].max()))
 return dict(endpoint_error_samples=extra,endpoint_error_seconds=extra/44100,raw_sample_bound='source_asset_peak_with_two_guards'if exact_sample else'full_signed16_range',maximum_mixs2_absolute_bound=maximum,first_maximum_seconds=at/44100,active_interval_count_at_maximum=int(active[at]),maxima_by_first_then_five_steady=percycle,below_unsaturated_limit_723=maximum<=723,margin=723-maximum,region_note_bounds={str(r):sorted({(x['velocity'],x['combined_bound'],x['total_level_lower'],x['per_voice_input_abs_bound'])for x in rows if x['region']==r})for r in target},release_proof='Env>=max(0,floor(age/max_clock_gap)-1); gap128(RR12)/16(RR18), scale0; assume minimum attenuation0 at KOFF, ignore all gate decay; retain through full release upperbound')

if __name__=='__main__':
 results=[calculate(x)for x in (0,735,1470,2940,4410)]
 result=dict(status='CONDITIONAL_ANALYTIC_BOUND_NOT_PHYSICAL_TIMING_CERTIFICATE',source_bgm_sha256='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131',loop_start_tick=seq['loop_start_tick'],loop_end_tick=seq['end_tick'],period_ticks=period,nominal_samples_per_tick=samples_per_tick,first_plus_steady_traversals=6,total_bus2_layer_notes=len(notes),channel_end_state_fixed_point=True,all_legal_bend_scales=scales,samples=sample_bounds,results=results,conditions=['Exact original BGM/tone/DSP driver revision; only BGM regions11/16/17 feed bus2','Original bank0 mixer and host return2=e0; unchanged MPRO/coefficients; sequence_volume<=128','Onset and KOFF each stay within stated +/-sample error of the nominal score timeline after one global shift per continuously playing segment','Ordered source CC7/CC11 state; no new external volume/tempo/bank changes, no missed KOFF or infinite pause','Source scale0 release progression; source sample always signed16, pitch/PLFO phase unrestricted within decoder contract','Source voice steals can reduce this upper bound, but are NOT quality approval or permission to drop target notes'],limits=['Input bound is proven only if its explicit timing/control conditions hold; no new independent clock measurement here','Finite20s DSP replay observations remain separate from original-driver execution and mathematical worstcase','No PS mixer clipping or target envelope fidelity claim; native gain headroom is a separate test'])
 (P/'interval-bound-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
