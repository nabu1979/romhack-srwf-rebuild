from pathlib import Path
import os,subprocess,json,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[3];G=P/'generated';G.mkdir(exist_ok=True)
Z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division']
obj=G/'scsp_lfo_mips.o'
subprocess.run([str(Z),'cc',*flags,'-c',str(P/'scsp_lfo.c'),'-o',str(obj)],env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(G/'zig-cache')),check=True)
undefined=subprocess.check_output(['nm','-u',str(obj)],text=True);assert not undefined.strip()
size=subprocess.check_output(['size',str(obj)],text=True);parts=size.splitlines()[-1].split()
r=dict(target='mipsel-freestanding mips1 soft-float',text_bytes=int(parts[0]),data_bytes=int(parts[1]),bss_bytes=int(parts[2]),undefined_symbols=[],object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),scope='Cross-compilation only, not linked game timing/ABI or measured cycle cost')
(P/'mips-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
