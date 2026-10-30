"""Private opt-in candidate only. Never patches originals, media, or repository."""
from pathlib import Path
import sys,subprocess,json,os,hashlib,argparse
P=Path(__file__).resolve().parent;ROOT=P.parents[4]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'))
from build_mips import FLAGS,suite
from mips import opcode_scan
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'mips-link');args=ap.parse_args();out=args.out.resolve();out.mkdir(exist_ok=False)
lock=suite.verify_sources();z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
N=ROOT/'srwf-recovery/private/native-entry-reconstruction/src';D=ROOT/'srwf-code-recovery/driver'
sources=[P/'rr0_natural.c',P/'rr0_native_adapter.c',P/'rr0_native_wrappers.c',P/'rr0_native_wrappers.S',N/'srwf_layer_native.c',N/'native_voice_fade.c']+[D/(s+'.c')for s in ['srwf_voice_lease','srwf_voice_shadow','srwf_owned_voice','srwf_release_tail','srwf_freestanding']]
env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(out/'cache-local'))
incs=sum([['-I',str(p)]for p in [P,N,*suite.INCLUDES]],[]);objects=[];reports=[]
for i,src in enumerate(sources):
 obj=out/f'{i}-{src.stem}.o';subprocess.run([str(z),'cc',*FLAGS,*incs,'-c',str(src),'-o',str(obj)],env=env,check=True);objects.append(obj)
 reports.append(dict(source=str(src.relative_to(ROOT)),sha256=suite.sha(src.read_bytes()),**opcode_scan(obj)))
ld=out/'adapter.ld';ld.write_text('''ENTRY(rra_native_flush_wrapper)
SECTIONS { . = 0x80260000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } . = ALIGN(16); .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) } }
''')
elf=out/'adapter.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,rra_native_flush_wrapper','-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],env=env,check=True)
assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
sy={f[2]:int(f[0],16)for l in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=l.split())==3}
report=dict(status='PASS_ISOLATED_NATIVE_ADAPTER_MIPS1_LINK',toolchain_sha256=lock['zig_binary_sha256'],elf_sha256=suite.sha(elf.read_bytes()),size=subprocess.check_output(['size',str(elf)],text=True),symbols=sy,sources=reports,limits=['Compiled+linked opt-in candidate, no media/native patch or installation','Original Flush emit is delegated to authenticated original addresses, never exported','Opcode closure does not certify CPU cost, elapsed clock qualification, audio or adoption'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ('symbols','sources')},indent=2))
