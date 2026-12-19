"""Freeze a positive-allowlisted authored-source recovery closure. No media."""
from pathlib import Path
import ast,hashlib,json,shutil
P=Path(__file__).resolve().parent;ROOT=P.parents[2];OUT=P/'checkpoint-v1'
if OUT.exists():raise ValueError('checkpoint already exists')
main=['REVIEW.md','RECOVERY.md','common_pipeline.py','run_batch.py','special_samples.py','test_pipeline.py','verify_profiles.py','verify_candidate_assets.py','make_checkpoint.py',
      'pipeline-regression.json','native-profile-verification.json','native-record61-verification.json','all65-candidate-verification.json','legacy-layer-tests.log']
sets={
'velocity':['velocity.py','velocity_oracle.cpp','test_velocity.py','README.md','result.json'],
'high_pitch':['high_pitch.py','integrate_candidate.py','test_high_pitch.py','test_integration.py','README.md','result.json','integration-result.json'],
'envelope':['common_envelope.py','test_common_envelope.py','gate_phase_proof.py','test_gate_phase_proof.py','README.md','RR0_RUNTIME_DESIGN.md','summary.json'],
'lfo':['scsp_lfo.c','scsp_lfo.h','scsp_lfo.py','verify.py','inventory.py','lfo_usage.py','test_lfo_usage.py','check_mips.py','README.md','verification.json','mips-check.json'],
'effects':['effects.py','effect_routing.py','inventory.py','test_effect_routing.py','reference_mixer.py','README.md','reference-mixer-check.json'],
'pingpong':['pingpong_candidate.py','compare_variants.py','README.md','report.json','variants.json'],
'record8-reference':['README.md','build_reference8.py','run_capture.py','analyze_target.py','execution.json','static-bound.json','target-gates.json','provenance.json'],
}
selected={P/x for x in main}
for folder,names in sets.items():selected.update(P/folder/x for x in names)
selected.update(P/x/'batch-report.json'for x in ['common-exact-batch-v2','common-candidate-batch-v3'])
search=[P]+[P/x for x in sets]+[ROOT/'srwf-code-recovery/tools']
queue=[x for x in selected if x.suffix=='.py'];seen=set()
while queue:
 path=queue.pop()
 if path in seen:continue
 seen.add(path)
 for node in ast.walk(ast.parse(path.read_text())):
  modules=[]
  if isinstance(node,ast.Import):modules=[a.name.split('.')[0]for a in node.names]
  elif isinstance(node,ast.ImportFrom)and node.module:modules=[node.module.split('.')[0]]
  for module in modules:
   found=next((folder/(module+'.py')for folder in search if(folder/(module+'.py')).is_file()),None)
   if found and found not in selected:selected.add(found);queue.append(found)
# Existing native C subset exercised by verify_profiles, and reference harness
# build source. Core/toolchain itself remains an explicit external prerequisite.
for name in ['srwf_layer_profile.c','srwf_layer_profile.h','srwf_layer_stream.c','srwf_layer_stream.h','srwf_voice_shadow.h']:
 selected.add(ROOT/'srwf-code-recovery/driver'/name)
selected.add(ROOT/'srwf-code-recovery/tools/ssf_reference_harness.cpp')
selected.add(ROOT/'srwf-recovery/private/audio-comparison/build_plan.py')
# Local headers transitively included by the native ABI verification subset.
changed=True
while changed:
 changed=False
 for path in list(selected):
  if path.suffix not in ('.c','.h'):continue
  import re
  for name in re.findall(r'^#include\s+"([^"]+)"',path.read_text(),re.M):
   candidate=path.parent/name
   if candidate.exists()and candidate not in selected:selected.add(candidate);changed=True
OUT.mkdir();files=[]
for src in sorted(selected):
 if not src.is_file():raise ValueError('missing closure file '+str(src))
 if src.suffix.lower()in ('.bin','.wav','.adpcm','.sfsc','.vh','.ssf','.csv','.o','.so'):raise ValueError('private artifact in source allowlist')
 rel=src.relative_to(ROOT);dst=OUT/'files'/rel;dst.parent.mkdir(parents=True,exist_ok=True);data=src.read_bytes();dst.write_bytes(data)
 files.append(dict(path=str(Path('files')/rel),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),kind='stage_source_or_evidence'if src.is_relative_to(P)else'unchanged_source_prerequisite'))
manifest=dict(scope='Frozen local code/evidence recovery closure; not an external-publication authorization',base_repository='nabu1979/romhack-srwf-rebuild',base_main='7daa5e76b01210c6d666d414beec0aed031074bc',content_files=len(files),total_files_including_manifest=len(files)+1,content_bytes=sum(x['bytes']for x in files),stage_files=sum(x['kind']=='stage_source_or_evidence'for x in files),unchanged_source_prerequisites=sum(x['kind']=='unchanged_source_prerequisite'for x in files),files=files,
 excluded=['Original user media/BIOS/extracted input bytes','All source/target waveform, ADPCM, generated profile/VAB/SFSC/SSF/plan/register CSV','Core/toolchain/executable compiler outputs','Large per-key/per-event inventory reports regenerable from code','Ongoing runtime_rr0/runtime_lfo/record61-native-trial'],
 private_input_requirements=['BGM.BIN SHA256 97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131','SDDRVS.TSK SHA256 59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8','Source-reference reconstruction additionally needs original SS executable0; actual PS playback uses original PS media/BIOS'],
 external_source_prerequisite='Approved ssfplay_tools commit a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d, existing139-blob verification; harness build binary not embedded',
 limits=['Candidate generation counts are not game/audio acceptance.','Source-only local snapshot; no push/upload performed.','Restore files under original workspace-relative locations before running scripts.'])
path=OUT/'CHECKPOINT_MANIFEST.json';path.write_text(json.dumps(manifest,indent=2)+'\n')
for row in files:
 data=(OUT/row['path']).read_bytes();assert len(data)==row['bytes']and hashlib.sha256(data).hexdigest()==row['sha256']
print(json.dumps({k:manifest[k]for k in ['content_files','total_files_including_manifest','content_bytes','stage_files','unchanged_source_prerequisites']},indent=2));print('manifest_sha256',hashlib.sha256(path.read_bytes()).hexdigest())
