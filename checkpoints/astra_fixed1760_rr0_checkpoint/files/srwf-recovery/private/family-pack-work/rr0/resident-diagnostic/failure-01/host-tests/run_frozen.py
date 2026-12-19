"""Run actual native C with synthetic RAM/read callbacks; never original ROM bytes."""
from pathlib import Path
import argparse,subprocess,json,hashlib,os
P=Path(__file__).resolve().parent
ROOT=P.parents[5]
while not (ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
ap=argparse.ArgumentParser();ap.add_argument('--sanitize',action='store_true');args=ap.parse_args()
D=ROOT/'srwf-code-recovery/driver';N=ROOT/'srwf-recovery/private/native-entry-reconstruction/src';A=ROOT/'srwf-recovery/private/astra-common-converter/runtime_lfo_native'
sources=[P/'reproduce_frozen.c',Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/src/rr0_native_adapter.c'),Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/src/rr0_natural.c'),N/'srwf_layer_native.c',N/'native_voice_fade.c']+[D/x for x in ['srwf_voice_lease.c','srwf_voice_shadow.c','srwf_owned_voice.c','srwf_release_tail.c']]
flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer']if args.sanitize else ['-O2']
binary=P/('reproduce_frozen_sanitized'if args.sanitize else 'reproduce_frozen')
cmd=['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function',*flags,*[f'-I{x}'for x in [P.parent/'src',Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/src'),N,A,D]],*map(str,sources),'-o',str(binary)]
subprocess.run(cmd,check=True)
env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')if args.sanitize else None
r=subprocess.check_output([str(binary)],text=True,env=env)
report=json.loads(r);report['source_sha256']={str(s.relative_to(ROOT)):hashlib.sha256(s.read_bytes()).hexdigest()for s in sources}
if args.sanitize:
 report['sanitizers']=['address','undefined'];report['leak_sanitizer']='NOT_RUN: executor ptrace compatibility; fixture and adapter allocate no heap'
(P/('frozen-sanitizer-report.json'if args.sanitize else 'frozen-report.json')).write_text(json.dumps(report,indent=2)+'\n')
print(r,end='')
