"""New ORIGINAL-duration record9 capability; no frozen edits/media/runtime activation.

The obsolete example's timer-all65 cache path is NOT recreated or bypassed.
Authenticated canonical-candidate-v3 provides the already regenerated immutable
sample conversion. The old bundle verifier still validates the unchanged profile
and sample eligibility; only NEW streams/certificate select owned completion.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,re,struct,sys
P=Path(__file__).resolve().parent
ROOT=P
while not (ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
A=ROOT/'srwf-recovery/private/astra-common-converter'
F=ROOT/'srwf-recovery/private/reconstruction-v5'
CANONICAL_ID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
CAPABILITY='owned-natural-completion-v1'
sys.path[:0]=[str(A),str(A/'effects'),str(A/'rr0-profile-candidate'),str(A/'envelope'),str(A/'velocity'),str(A/'rr0-gate-lowering'),str(F),str(ROOT/'srwf-code-recovery/tools')]
import common_pipeline as cp
from prepare_canonical_candidate import verify_candidate
from rr0_profile_candidate import build_candidate_profile,verify_candidate_bundle,FORCE_STOP_FASTEST_LINEAR_SHIFT0
from rr0_gate_lowering import compile_gates,TargetContract
from common_envelope import timing_plan
from velocity import driver_v220_velocity
from source_tempo_state import increment
from layer_note_stream import pack
from layer_score import decode
from effects import prove_disabled_inputs
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
digest=lambda v:sha(canonical(v))
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def prepare():
 candidate=F/'canonical-candidate-v3';verify_candidate(candidate,CANONICAL_ID)
 cache=candidate/'cache/record-9';I=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
 raw=(I/'BGM.BIN').read_bytes();driver=(I/'SDDRVS.TSK').read_bytes();src=cp.parse_record(raw,driver,9);plans=cp.reachable(src['plans'])
 ins=json.loads((cache/'instruments.json').read_text());samples=ins['samples'];adpcm=(cache/'samples.adpcm').read_bytes()
 # Independently reproduce cached source-geometry admission, in addition to the
 # pinned full-candidate byte inventory. This is reuse, NOT new conversion.
 converted=copy.deepcopy(src['bank']);lookup={tuple(s['source_geometry']):s['sample_id']for s in samples}
 for instrument in converted['instruments']:
  for r in instrument['regions']:
   if r['valid']:r['sample_id']=lookup[tuple(r[x]for x in ('sample_relative_offset','pcm_bits','pcm_frames','loop_start_frames','loop_mode'))]
 if converted['instruments']!=ins['instruments']:raise ValueError('canonical sample/source geometry mismatch')
 for s in samples:
  if sha(adpcm[s['bank_offset']:s['bank_offset']+s['adpcm_size']])!=s['sha256']:raise ValueError('sample hash')
 pitches={}
 for phase in cp.phases(plans):
  for n in phase['notes']:
   r=phase['regions'][n['region_id']];pitches[n['region_id'],n['key']]=cp.corrected_pitch(samples[n['sample_id']]['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents'])['register']
 certs={}
 for rid,r in enumerate(plans['first']['regions']):
  d=cp.decode_layer(src['tone'][r['region_offset']:r['region_offset']+32])
  if d['envelope']['release']!=0:continue
  sm=samples[r['sample_id']]
  certs[rid]=dict(key=r['key_low'],envelope=d['envelope'],terminal_flags=sm['encoding_plan']['terminal_flags'],hardware_pitch_lfo_depth=d['hardware_lfo']['pitch_depth_code'],hardware_amp_lfo_depth=d['hardware_lfo']['amp_depth_code'],software_peg=int(d['driver_flags']['software_peg_enabled']),software_plfo=int(d['driver_flags']['software_plfo_enabled']),portamento=src['bank']['instruments'][r['source_program']]['portamento'],decoded_frames=sm['encoding_plan']['padded_frames']+28,pitch=pitches[rid,r['key_low']],source_record=9,source_region=r.get('source_region_id',rid))
 header=dict(program_count=len(src['bank']['instruments']),ppqn=src['ppqn'],loop_start_tick=src['sequence'].get('loop_start_tick'),end_tick=src['sequence']['end_tick'])
 lowered,proof=compile_gates(plans,certs,loop_start_tick=header['loop_start_tick'],end_tick=header['end_tick'],max_increment=max(increment(t,src['ppqn'])for _,t in src['tempos']),contract=TargetContract(target_callback_min_samples=735,kon_to_koff_delay_max_samples=1470,extra_callback_margin=0))
 old=build_candidate_profile(cp.profile,candidate_mode='conditional-candidate',record=9,tone=src['tone'],bank=src['bank'],driver=driver,original_plans=plans,lowered_plans=lowered,lowering_certificate=proof,region_certificates=certs,samples=samples,adpcm=adpcm,pitches=pitches,header=header,tempo_segments=src['tempos'],force_release_policy=FORCE_STOP_FASTEST_LINEAR_SHIFT0,envelope_fallback=timing_plan,velocity=driver_v220_velocity,allow_extended_lfo=True,eliminate_disabled_lfo=True)
 verify_candidate_bundle(old)
 if old['profile']['c'].encode()!=(cache/'profile.c').read_bytes():raise ValueError('static profile changed')
 if digest(old['certificate'])!=digest(json.loads((cache/'rr0-profile-bundle-certificate.json').read_text())):raise ValueError('old instrument eligibility replay differs')
 if digest(lowered)!=digest(json.loads((cache/'shared-plans.json').read_text())):raise ValueError('old plan basis changed')
 newpair=pack(plans,pitches,**header)
 vh,vreport=cp.stage_vab(plans,samples,adpcm,old['profile']['keyfits'],src['tone'],prove_disabled_inputs(src['effects']))
 if vh!=(cache/'staged.vh').read_bytes():raise ValueError('staged VAB changed')
 # Original durations are the ONLY musical stream change from old conditional.
 duration_changes={};roundtrips={}
 for phase,plan in [('first',plans['first']),('steady',plans['loop'])]:
  h,newrows=decode(newpair[phase],profile=newpair['profile']);_,oldrows=decode(old['streams'][phase],profile=old['streams']['profile'])
  if len(newrows)!=len(oldrows):raise ValueError('event count changed')
  changes=[]
  for index,(n,o)in enumerate(zip(newrows,oldrows)):
   if {k:v for k,v in n.items()if k!='duration'}!={k:v for k,v in o.items()if k!='duration'}:raise ValueError('onset/order/control/pitch changed')
   if n!=o:
    if n['type']!='note' or n['region']not in certs:raise ValueError('non-RR0 musical change')
    changes.append(dict(event_index=index,region=n['region'],original_duration=n['duration'],conditional_duration=o['duration']))
  if newpair[phase+'_groups']!=old['streams'][phase+'_groups']or newpair[phase+'_silent']!=old['streams'][phase+'_silent']:raise ValueError('groups/silent timers changed')
  duration_changes[phase]=changes;roundtrips[phase]=dict(events=len(newrows),notes=len(plan['notes']),changed_rr0_durations=len(changes),sfsc_bytes=len(newpair[phase]),groups_bytes=len(newpair[phase+'_groups']))
 return src,plans,samples,adpcm,old,newpair,vh,header,duration_changes,roundtrips,cache

def replace_descriptors(assets,assembly,out,cache,pair):
 # Bounded exact lexical replacements, never rewriting other registrations.
 def once(text,old,new):
  if text.count(old)!=1:raise ValueError('descriptor boundary: '+old)
  return text.replace(old,new)
 oldfirst=len((cache/'first.sfsc').read_bytes());oldsteady=len((cache/'steady.sfsc').read_bytes())
 assets=once(assets,f'r9_first[{oldfirst}]',f'r9_first[{len(pair["first"])}]')
 assets=once(assets,f'r9_steady[{oldsteady}]',f'r9_steady[{len(pair["steady"])}]')
 assets=once(assets,f',r9_first,{oldfirst},&record9_profile,',f',r9_first,{len(pair["first"])},&record9_profile,')
 assets=once(assets,f'r9_steady,{oldsteady},r9_first_groups',f'r9_steady,{len(pair["steady"])},r9_first_groups')
 for phase in ('first','steady'):
  for ext in ('sfsc','groups'):
   assembly=once(assembly,str(cache/f'{phase}.{ext}'),str(out/f'{phase}.{ext}'))
 return assets,assembly

def build(out):
 out=Path(out).resolve()
 if out.exists():raise ValueError('fresh output directory required')
 src,plans,samples,adpcm,old,pair,vh,header,changes,roundtrips,cache=prepare();out.mkdir(parents=True)
 regions=[]
 for oldid in old['certificate']['identities']:
  rid=oldid['region'];r=plans['first']['regions'][rid];sm=samples[r['sample_id']]
  identity=dict(**oldid,sample=r['sample_id'],bank_offset=sm['bank_offset'],adpcm_bytes=sm['adpcm_size'],decoded_frames=sm['encoding_plan']['padded_frames']+28,adsr1=0x0cff,adsr2=0x5fc0)
  identity['certificate_u32']=int(digest(identity)[:8],16)
  if not identity['certificate_u32']:raise ValueError('zero short certificate')
  regions.append(identity)
 if len({r['certificate_u32']for r in regions})!=len(regions):raise ValueError('short certificate collision')
 for phase in ('first','steady'):
  (out/f'{phase}.sfsc').write_bytes(pair[phase]);(out/f'{phase}.groups').write_bytes(pair[phase+'_groups']);save(out/f'{phase}-silent.json',pair[phase+'_silent'])
 # Copies are private source-derived artifacts only, no new media or upload.
 (out/'profile.c').write_bytes((cache/'profile.c').read_bytes());(out/'samples.adpcm').write_bytes(adpcm);(out/'staged.vh').write_bytes(vh)
 save(out/'shared-plans.original.json',plans);save(out/'stream-profile.json',pair['profile']);save(out/'duration-diff.private.json',changes)
 metadata=module(A/'runtime_lfo_bridge/metadata.py','rr0_original_metadata');_,sidecar=metadata.build(src['tone'],(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes(),plans,samples,old['profile']['disabled_lfo_proofs'])
 if sidecar!=(F/'canonical-candidate-v3/evidence/descriptors/metadata-9.bin').read_bytes():raise ValueError('LFO/source metadata changed')
 (out/'metadata-9.bin').write_bytes(sidecar)
 cert=dict(schema='srwf-rr0-original-owned-natural-v1',capability=CAPABILITY,status='ISOLATED_ORIGINAL_DURATION_ASSET_NOT_RUNTIME_AUDIO_ACCEPTANCE',record=9,canonical_instrument_basis=CANONICAL_ID,original_plans_sha256=digest(plans),old_conditional_bundle_unchanged=True,old_conditional_bundle_digest=old['certificate']['certificate_digest'],new_gate_policy='ORIGINAL source duration requests musical gate; exact onset/KON consumer + warmup + own ENDX authorizes natural native release',force_release_policy=FORCE_STOP_FASTEST_LINEAR_SHIFT0,regions=regions,profile_sha256=sha((out/'profile.c').read_bytes()),sample_adpcm_sha256=sha(adpcm),staged_vh_sha256=sha(vh),metadata_sha256=sha(sidecar),streams={phase:dict(sfsc_sha256=sha(pair[phase]),groups_sha256=sha(pair[phase+'_groups']),silent_sha256=digest(pair[phase+'_silent']),**roundtrips[phase])for phase in ('first','steady')},physical_timing_accepted=False,audio_accepted=False,limits=['Capability is not the old conditional bundle relabeled. Old bundle remains unchanged and rejected as owned-natural capability.','Static ADSR/sample/VAB reused byte-exact; original note durations only, no P735/H1470 gate extension.','Runtime must authenticate loaded bank/sample certificate, native identity and exact consumed onset.','Stationary timer may hold forever; explicit force queues bounded Stop without permitting premature bank unpin.','No media/runtime adoption, audio or allocator-contention acceptance.'])
 cert['certificate_digest']=digest(cert);save(out/'owned-natural-certificate.json',cert)
 headertext='''#ifndef SRWF_RECORD9_OWNED_NATURAL_CAPABILITY_H\n#define SRWF_RECORD9_OWNED_NATURAL_CAPABILITY_H\n#include <stdint.h>\nstruct rra_record9_region {uint32_t certificate;uint16_t region,sample,key,pitch,decoded_frames;uint32_t bank_offset,adpcm_bytes;};\nextern const char rra_record9_capability[];\nextern const uint8_t rra_record9_bundle_id[32];\nextern const struct rra_record9_region rra_record9_regions[2];\n#endif\n'''
 (out/'record9_capability.h').write_text(headertext)
 c='#include "record9_capability.h"\nconst char rra_record9_capability[]="'+CAPABILITY+'";\nconst uint8_t rra_record9_bundle_id[32]={'+','.join(str(x)for x in bytes.fromhex(cert['certificate_digest']))+'};\nconst struct rra_record9_region rra_record9_regions[2]={'+','.join('{%du,%d,%d,%d,%d,%d,%du,%du}'%(r['certificate_u32'],r['region'],r['sample'],r['key'],r['target_pitch'],r['decoded_frames'],r['bank_offset'],r['adpcm_bytes'])for r in regions)+'};\n'
 (out/'record9_capability.c').write_text(c)
 desc=F/'canonical-candidate-v3/evidence/descriptors';assets,assembly=replace_descriptors((desc/'all65_assets.c').read_text(),(desc/'streams.S').read_text(),out,cache,pair)
 (out/'all65_assets.original-duration.c').write_text(assets);(out/'streams.original-duration.S').write_text(assembly)
 report=dict(status='PASS_DISTINCT_ORIGINAL_DURATION_OWNED_NATURAL_ASSETS',capability=CAPABILITY,certificate_digest=cert['certificate_digest'],regions=regions,streams=roundtrips,static_profile_sample_vab_metadata_byte_exact=True,onset_control_pitch_group_silent_order_preserved=True,old_conditional_bundle_unchanged=True,private_derived_artifacts_not_exportable=['*.sfsc','*.groups','*.bin','samples.adpcm','staged.vh','shared-plans.original.json','duration-diff.private.json','all65_assets.original-duration.c','streams.original-duration.S','profile.c'],files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(out.iterdir())if p.is_file()},limits=cert['limits'])
 save(out/'converter-report.json',report);verify_candidate(F/'canonical-candidate-v3',CANONICAL_ID);return report
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'generated');args=ap.parse_args();r=build(args.out);print(json.dumps({k:v for k,v in r.items()if k not in('files','private_derived_artifacts_not_exportable')},indent=2))
