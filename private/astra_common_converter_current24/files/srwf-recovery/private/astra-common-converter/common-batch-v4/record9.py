"""Certificate-bound record9 frontend; no legacy/exact-mode interception."""
from pathlib import Path
import importlib.util,json,hashlib,sys
P=Path(__file__).resolve().parent;A=P.parent
sys.path[:0]=[str(A),str(A/'effects'),str(A/'rr0-profile-candidate')]
import common_pipeline as cp
from effects import prove_disabled_inputs

def build(raw,driver,out,progress=None):
 out=Path(out)
 if out.exists():raise ValueError('new record output required')
 out.mkdir(parents=True)
 def stage(n):
  if progress:progress(n)
 def js(name,value):(out/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
 stage('rr0_certificate_preflight')
 manifest=A/'rr0-profile-candidate/SOURCE_MANIFEST.json'
 if not manifest.exists():manifest=A/'rr0-profile-candidate/MANIFEST.json'
 if cp.sha(manifest.read_bytes())!='15e2183e9c531149a88fb46ef0b457bff4ae69bdbb7e15663bc8daab46da6689':raise ValueError('frozen RR0 profile helper manifest changed')
 for f in json.loads(manifest.read_text())['files']:
  if cp.sha((manifest.parent/f['path']).read_bytes())!=f['sha256']:raise ValueError('RR0 helper source/evidence changed')
 from rr0_profile_candidate import verify_candidate_bundle
 spec=importlib.util.spec_from_file_location('rr0_v4_checked_example',A/'rr0-profile-candidate/example.py');example=importlib.util.module_from_spec(spec);spec.loader.exec_module(example)
 args,bundle=example.build();src=cp.parse_record(raw,driver,9)
 if args['driver']!=driver or args['tone']!=src['tone']:raise ValueError('batch input/helper input disagreement')
 stage('rr0_bundle_profile_and_streams');verify_candidate_bundle(bundle)
 plans=bundle['lowered_plans'];prof=bundle['profile'];pair=bundle['streams'];samples=args['samples'];adpcm=args['adpcm']
 stage('staged_vab');vh,vreport=cp.stage_vab(plans,samples,adpcm,prof['keyfits'],src['tone'],prove_disabled_inputs(src['effects']))
 verify_candidate_bundle(bundle) # exact consistency recheck immediately before writes
 used={n['region_id']for p in cp.phases(src['plans'])for n in p['notes']}
 js('source-feature-inventory',dict(record=9,used_regions=sorted(used),regions=[dict(region=i,used=i in used,reasons=cp.legacy_reasons(src['tone'],src['bank'],r))for i,r in enumerate(src['plans']['first']['regions'])]))
 js('shared-plans',plans)
 # Preserve the verified unchanged converter's complete instrument/sample data.
 converter,_=cp.verified_sample_cache(9);converted,again_samples,again_adpcm=converter(src['bank'],src['tone'],400000)
 if samples!=again_samples or adpcm!=again_adpcm:raise AssertionError('sample cache changed during bundle')
 (out/'samples.adpcm').write_bytes(adpcm);js('instruments',dict(instruments=converted['instruments'],samples=samples))
 js('stream-profile',pair['profile'])
 for phase in ('first','steady'):
  if pair[phase]is None:continue
  (out/(phase+'.sfsc')).write_bytes(pair[phase]);(out/(phase+'.groups')).write_bytes(pair[phase+'_groups']);js(phase+'-silent',pair[phase+'_silent'])
 (out/'profile.c').write_text(prof['c']);js('keyfits',prof['keyfits']);js('native-mapping',prof['mapping']);js('lfo-diagnostics',prof['lfo_diagnostics']);js('disabled-lfo-proofs',prof['disabled_lfo_proofs'])
 (out/'staged.vh').write_bytes(vh);js('staged-verification',vreport);js('rr0-profile-bundle-certificate',bundle['certificate']);js('rr0-lowering-certificate',args['lowering_certificate'])
 manifest=dict(record=9,registration_count_not_distinct_title_count=65,title_identity_confirmed=False,status='CONDITIONAL_RR0_ASSET_CANDIDATE_NOT_RUNTIME_OR_AUDIO_ACCEPTANCE',sample_bytes=len(adpcm),samples=len(samples),regions=len(plans['first']['regions']),native_programs=len(plans['first']['native_programs']),first_notes=len(plans['first']['notes']),steady_notes=len(plans['loop']['notes']),candidate_extended_envelope=True,extended_lfo_runtime_required=any(x['lfo']['frequency_code']!=20 or x['lfo']['pitch_depth_code']not in(0,4)or x['lfo']['pitch_wave']=='noise'or x['lfo']['amp_wave']=='noise'for x in prof['lfo_diagnostics']),feature_engine_policy=dict(extended_envelope_enabled=True,extended_lfo_enabled=True,conditional_rr0_gate_lowering=True),rr0_target_contract=bundle['certificate']['target_contract'],rr0_force_release_policy=bundle['certificate']['force_release_policy'],rr0_physical_timing_accepted=False,rr0_audio_accepted=False,source_bgm_sha256=cp.sha(raw),source_driver_sha256=cp.sha(driver),files={p.name:dict(bytes=p.stat().st_size,sha256=cp.sha(p.read_bytes()))for p in out.iterdir()if p.is_file()},limits=['No source RR0 finite-release fit: natural-gate delay and separate forced-stop policy are coupled by certificate.','Target callback >=735 samples and relative KON/KOFF displacement <=1470 samples are explicit UNMEASURED conditions.','No music mapping, installed media, actual SPU coexistence or audio acceptance.','Source bus1 retains existing binary EON approximation; other envelope/LFO candidates retain their limits.'])
 js('compile-report',manifest);stage('complete');return manifest
