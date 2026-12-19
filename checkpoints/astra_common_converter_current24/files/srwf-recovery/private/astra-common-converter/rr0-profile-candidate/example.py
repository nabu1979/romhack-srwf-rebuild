"""Minimal opt-in call using existing local private inputs; emits metadata only.
No sample conversion, VAB/media write, or exact-mode change.
"""
from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent;ROOT=P.parents[3];COMMON=P.parent
sys.path[:0]=[str(COMMON),str(COMMON/'envelope'),str(COMMON/'velocity'),str(COMMON/'rr0-gate-lowering'),str(ROOT/'srwf-code-recovery/tools')]
import common_pipeline as cp
from common_envelope import timing_plan
from velocity import driver_v220_velocity
from rr0_gate_lowering import compile_gates,TargetContract
from rr0_profile_candidate import build_candidate_profile,verify_candidate_bundle,FORCE_STOP_FASTEST_LINEAR_SHIFT0
from source_tempo_state import increment

def prepare():
 raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
 driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 src=cp.parse_record(raw,driver,9);plans=cp.reachable(src['plans'])
 converter,basis=cp.verified_sample_cache(9);converted,samples,adpcm=converter(src['bank'],src['tone'],400000)
 pitches={}
 for p in cp.phases(plans):
  for n in p['notes']:
   r=p['regions'][n['region_id']];sm=samples[n['sample_id']]
   pitches[n['region_id'],n['key']]=cp.corrected_pitch(sm['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents'])['register']
 certificates={}
 for rid,r in enumerate(plans['first']['regions']):
  d=cp.decode_layer(src['tone'][r['region_offset']:r['region_offset']+32])
  if d['envelope']['release']!=0:continue
  sm=samples[r['sample_id']]
  certificates[rid]=dict(key=r['key_low'],envelope=d['envelope'],terminal_flags=sm['encoding_plan']['terminal_flags'],hardware_pitch_lfo_depth=d['hardware_lfo']['pitch_depth_code'],hardware_amp_lfo_depth=d['hardware_lfo']['amp_depth_code'],software_peg=int(d['driver_flags']['software_peg_enabled']),software_plfo=int(d['driver_flags']['software_plfo_enabled']),portamento=src['bank']['instruments'][r['source_program']]['portamento'],decoded_frames=sm['encoding_plan']['padded_frames']+28,pitch=pitches[rid,r['key_low']],source_record=9,source_region=r.get('source_region_id',rid))
 header=dict(program_count=len(src['bank']['instruments']),ppqn=src['ppqn'],loop_start_tick=src['sequence'].get('loop_start_tick'),end_tick=src['sequence']['end_tick'])
 # Explicit parent-selected conditional example, NOT a measurement/acceptance.
 contract=TargetContract(target_callback_min_samples=735,kon_to_koff_delay_max_samples=1470,extra_callback_margin=0)
 lowered,proof=compile_gates(plans,certificates,loop_start_tick=header['loop_start_tick'],end_tick=header['end_tick'],max_increment=max(increment(t,src['ppqn'])for ticks,t in src['tempos']),contract=contract)
 return dict(candidate_mode='conditional-candidate',record=9,tone=src['tone'],bank=src['bank'],driver=driver,original_plans=plans,lowered_plans=lowered,lowering_certificate=proof,region_certificates=certificates,samples=samples,adpcm=adpcm,pitches=pitches,header=header,tempo_segments=src['tempos'],force_release_policy=FORCE_STOP_FASTEST_LINEAR_SHIFT0,envelope_fallback=timing_plan,velocity=driver_v220_velocity,allow_extended_lfo=True,eliminate_disabled_lfo=True)

def build():
 args=prepare();bundle=build_candidate_profile(cp.profile,**args)
 verify_candidate_bundle(bundle) # required again immediately before writing
 return args,bundle

if __name__=='__main__':
 args,b=build()
 print(json.dumps(dict(certificate=b['certificate'],profile_keyfits=len(b['profile']['keyfits']),profile_regions=len(b['profile']['rows']),streams={n:len(b['streams'][n])if b['streams'][n]is not None else None for n in('first','steady')}),indent=2))
