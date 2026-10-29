from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={
 'rr0-gate-lowering':'2014e82cf789ce791486023e21456d68b500d53c8c815f4557a7eb1bcabf3de7',
 'runtime_rr0':'f4be9aa07a24e020768095dd46bd33ae1676a9855afbdd2c7d535e0949e09f4c'}
frozen={}
for name,digest in expected.items():
 base=P.parent/name;assert sha(base/'SOURCE_MANIFEST.json')==digest
 j=json.loads((base/'SOURCE_MANIFEST.json').read_text())
 for r in j['files']:assert sha(base/r['path'])==r['sha256'],(name,r['path'])
 frozen[name]=dict(manifest_sha256=digest,verified_files=len(j['files']))
assert sha(P.parent/'envelope/common_envelope.py')=='eeba6d569bc186931091aee206c1b703436e11759c915921265f4e59a27c7f13'
assert sha(P.parent/'envelope/MANIFEST.json')=='ba5fb9ab7385a1c946af31191d846c7d838fd8ae984322e5e6255135926f97d2'
log=(P/'test.log').read_text();assert 'Ran 10 tests'in log and '\nOK\n'in log
ex=json.loads((P/'example-result.json').read_text());c=ex['certificate'];assert ex['profile_regions']==25 and ex['profile_keyfits']==160
assert c['target_contract']['target_callback_min_samples']==735 and c['target_contract']['kon_to_koff_delay_max_samples']==1470 and c['target_contract']['extra_callback_margin']==0
assert(c['adsr1'],c['adsr2'])==(0xcff,0x5fc0)and not c['physical_timing_accepted']and not c['audio_accepted']
deps=[P.parent/'common_pipeline.py',P.parent/'envelope/common_envelope.py',P.parent/'velocity/velocity.py',P.parent/'rr0-gate-lowering/rr0_gate_lowering.py']
deps += [ROOT/'srwf-code-recovery/tools'/n for n in ('ss_analysis_tones.py','ss_control_analysis.py','ss_envelope_plan.py','ss_native_timing_fit.py','ss_reference_envelope.py','source_tempo_state.py','layer_note_stream.py','layer_score.py')]
report={'status':'PASS_OPT_IN_PROFILE_CERTIFICATE_GUARDS_NOT_GAME_OR_PHYSICAL_TIMING_ACCEPTANCE','guard_tests':10,'record':9,'profile_regions':25,'keyfits':160,'certified_rr0_keyfits':2,'unchanged_fallback_keyfits':158,'legacy_rr0_refusal_preserved':True,'exact_mode_refused':True,'force_release_policy':c['force_release_policy'],'target_contract':c['target_contract'],'physical_timing_accepted':False,'audio_accepted':False,'frozen_stages_verified':frozen,'frozen_envelope_verified':True,'dependencies':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)}for p in deps],'generated_game_assets_written':False,'external_save':False}
(P/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
files=sorted(p for p in P.iterdir()if p.is_file()and p.name!='SOURCE_MANIFEST.json'and p.suffix in('.py','.md','.json','.log'))
m={'scope':'self-authored helper/tests/metadata only; no external publication authorization','count':len(files),'excludes':['__pycache__/','ROM/BIOS/PCM/ADPCM/VAB/media/packed score/profile C arrays'],'files':[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)}for p in files]}
(P/'SOURCE_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
print('PASS frozen stages and explicit candidate policy/contract verified');print('SOURCE_ONLY_FILES',len(files));print('SOURCE_MANIFEST_SHA256',sha(P/'SOURCE_MANIFEST.json'))
