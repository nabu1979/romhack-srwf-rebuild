"""Compile unchanged project sources and read the private generated score."""
import hashlib,json,os,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
here=root/'private/timing_gate_regression'
here.mkdir(parents=True,exist_ok=True)
sources=[root/'tools/short_gate_dispatch_test.c']+[root/'driver'/n for n in ('srwf_stream_player.c','srwf_score_stream.c','srwf_owned_voice.c','srwf_voice_lease.c','srwf_voice_shadow.c')]
score=root/'private/native_trial_data/score.sfsc'
command=['gcc','-std=c99','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(root/'driver'),*map(str,sources),'-o',str(here/'regression')]
subprocess.run(command,check=True)
r=subprocess.run([str(here/'regression'),str(score)],check=True,text=True,capture_output=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
(here/'result.txt').write_text(r.stdout)
report={'method':'Compiled unchanged production scheduler/ownership-mask routines; fake first-free allocator and tick-entry Flush mask reset, not native audio emulation.','source_hashes':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sources},'score_sha256':hashlib.sha256(score.read_bytes()).hexdigest(),'result':r.stdout.splitlines()[-1],'limits':['No game-score bytes embedded in diagnostic source or report.','No original CPU Flush emulation in this harness; original hook ordering is audited separately.','One-second clock assumes60 calls; actual game callback cadence has not been measured here.']}
(root/'manifests/short-gate-dispatch.json').write_text(json.dumps(report,indent=2)+'\n');print(r.stdout)
