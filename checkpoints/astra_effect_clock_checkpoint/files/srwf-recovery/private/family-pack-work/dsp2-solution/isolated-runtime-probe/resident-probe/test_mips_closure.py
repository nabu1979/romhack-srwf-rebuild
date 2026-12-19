"""Fresh source-only MIPS-I closure with explicit load-delay-safe policy."""
if not __debug__:
 raise RuntimeError('Verification requires assertions; Python -O is not supported')
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
R=Path(__file__).resolve().parent;Q=R.parent;P=Q.parents[4]/'srwf-recovery/private/reconstruction-v5';A=P.parent/'astra-common-converter'
sys.path.insert(0,str(A/'common-current'));import suite
from mips import opcode_scan
FLAGS=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 lock=suite.verify_sources();out=a.out.resolve();
 if Q not in out.parents:raise ValueError('isolated output required')
 out.mkdir(parents=True,exist_ok=False)
 z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 if suite.sha(z.read_bytes())!=lock['zig_binary_sha256']:raise ValueError('toolchain identity')
 inc=sum([['-I',str(p)]for p in [R,Q,P/'src',*suite.INCLUDES]],[])
 sources=[P/'src'/p.name if p.name in ('common_player_v2.c','srwf_layer_native.c') else p for p in suite.SOURCES]+[suite.D/'srwf_freestanding.c']
 sources=[Q/p.name if p.name in ('lfo_player.c','layer_profile_v2.c') else R/p.name if p.name in ('resident_bank.c','common_player_v2.c') else p for p in sources]
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local-cache'))
 objects=[];rows=[];exports=set()
 for i,p in enumerate(sources):
  o=out/f'{i}-{p.stem}.o';subprocess.run([str(z),'cc',*FLAGS,*inc,'-c',str(p),'-o',str(o)],env=env,check=True);objects.append(o)
  values=subprocess.check_output(['size',str(o)],text=True).splitlines()[-1].split()
  unresolved=[x.split()[-1]for x in subprocess.check_output(['nm','-u',str(o)],text=True).splitlines()]
  rows.append(dict(source=str(p.relative_to(suite.ROOT)),source_sha256=suite.sha(p.read_bytes()),object_sha256=suite.sha(o.read_bytes()),text=int(values[0]),data=int(values[1]),bss=int(values[2]),undefined=unresolved,**opcode_scan(o)))
  for line in subprocess.check_output(['nm','--defined-only',str(o)],text=True).splitlines():
   f=line.split()
   if len(f)==3 and f[1].isupper():exports.add(f[2])
 missing=set(x for r in rows for x in r['undefined'])-exports
 if missing:raise ValueError(('external helpers',sorted(missing)))
 suite.verify_sources()
 report=dict(status='PASS_ISOLATED_EFFECT_RESIDENT_MIPS_I_OBJECT_CLOSURE',zig_sha256=lock['zig_binary_sha256'],flags=FLAGS,objects=rows,text=sum(r['text']for r in rows),data=sum(r['data']for r in rows),bss=sum(r['bss']for r in rows),remaining_external_symbols=[],limits=['No native game-entry/loader/media link or GUI playback.','MIPS opcode closure is not execution/cycle evidence; veneers tested separately.','Delay-slot filling explicitly disabled to preserve examined MIPS-I load-delay policy.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='objects'},indent=2))
if __name__=='__main__':main()
