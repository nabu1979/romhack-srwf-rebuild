"""Compile only the unconnected helper using the already approved pinned toolchain."""
from pathlib import Path
import sys,subprocess,json,os,hashlib,argparse
P=Path(__file__).resolve().parent;ROOT=P.parents[5]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'))
from build_mips import FLAGS,suite
from mips import opcode_scan
lock=suite.verify_sources();z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'mips-object');args=ap.parse_args();out=args.out.resolve();out.mkdir(exist_ok=False)
env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(out/'cache-local'))
obj=out/'rr0_run_domain.o'
subprocess.run([str(z),'cc',*FLAGS,'-I',str(P.parent.parent/'cpu-max-clock'),'-c',str(P/'rr0_run_domain.c'),'-o',str(obj)],env=env,check=True)
undef=subprocess.check_output(['nm','-u',str(obj)],text=True).strip();assert not undef,undef
report=dict(status='PASS_UNCONNECTED_MIPS1_OBJECT',toolchain_sha256=lock['zig_binary_sha256'],source_sha256=hashlib.sha256((P/'rr0_run_domain.c').read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),size=subprocess.check_output(['size',str(obj)],text=True),undefined=undef,**opcode_scan(obj),limits=['Compiled only; no link/media/runtime activation','No actual MIPS execution or timing acceptance'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
