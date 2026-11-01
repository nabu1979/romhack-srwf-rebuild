#!/usr/bin/env python3
from pathlib import Path
import sys,os,struct,subprocess,json,hashlib
from prepare_f_portrait_candidate import read,write,ramstart
class st:
 read=staticmethod(read);write=staticmethod(write);ramstart=staticmethod(ramstart)
from build_f_skip_input_probe import verify_fixed_gp
import argparse
parser=argparse.ArgumentParser(description="Authenticated fixed-state MAIN wait scheduling trace; private inputs only")
for name in ("workspace","state","out","core","media-build","music-build"):parser.add_argument("--"+name,type=Path,required=True)
parser.add_argument('--service',action='store_true')
parser.add_argument('--poll-service',action='store_true',help='service interrupt-enabled queries as well as positive waits, once per frame')
args=parser.parse_args()
if not __debug__:raise ValueError("preimage checks require normal Python")
repo=Path(__file__).resolve().parents[1]
from inspect_f_transition_state import inspect_transition
music=json.loads(args.music_build.read_text())
if music['symbols']['rbg_diagnostics']!=0x8057eec0:raise ValueError('stage22 diagnostic ABI')
auth=inspect_transition(args.state.read_bytes(),args.core.read_bytes(),json.loads(args.media_build.read_text()),music)
if auth['bank']['faults'] or auth['bank']['pending_mask']:raise ValueError('clean bank state required')
if args.out.exists() or "private" not in args.out.resolve().parts:raise ValueError("fresh private output required")
out=args.out;out.mkdir(parents=True)
c=(repo/'driver/rebuild/trace_main_yield.c').read_text()
(out/'probe.c').write_text(c)
z=str(args.workspace/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig')
flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(out/'global'),ZIG_LOCAL_CACHE_DIR=str(out/'local'))
subprocess.run([z,'cc',*flags,'-c',str(out/'probe.c'),'-o',str(out/'probe.o')],env=env,check=True)
(out/'probe.ld').write_text('SECTIONS { . = 0x80700000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }')
subprocess.run([z,'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-nostdlib','-Wl,-e,main_wait','-Wl,-T,'+str(out/'probe.ld'),str(out/'probe.o'),'-o',str(out/'probe.elf')],env=env,check=True)
e=(out/'probe.elf').read_bytes();off=struct.unpack_from('<I',e,32)[0];ent,n,_=struct.unpack_from('<HHH',e,46);sects=[struct.unpack_from('<10I',e,off+ent*i) for i in range(n)];sects=[s for s in sects if s[2]&2 and s[5]]
assert not subprocess.check_output(['nm','-u',str(out/'probe.elf')]).strip()
sym={v[2]:int(v[0],16)for l in subprocess.check_output(['nm','-n',str(out/'probe.elf')],text=True).splitlines() if len(v:=l.split())==3}
end=max(s[3]+s[5] for s in sects);assert end<0x8070f000
image=bytearray(0xf040)
for s in sects:
 if s[2]&4:verify_fixed_gp(e[s[4]:s[4]+s[5]])
 if s[1]!=8:image[s[3]-0x80700000:s[3]-0x80700000+s[5]]=e[s[4]:s[4]+s[5]]
p=args.state;h,d=st.read(p);r=st.ramstart(d)
assert not any(d[r+0x700000:r+0x70f040])
ex=(args.workspace/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
assert hashlib.sha256(ex).hexdigest()=="8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d"
patches=[]
for addr,name,tramp in [(0x8010291c,'main_wait',0xf000)]:
 before=ex[addr-0x80010000+0x800:addr-0x80010000+0x808];assert d[r+addr-0x80000000:r+addr-0x80000000+8]==before
 # The two displaced instructions must not branch or use PC-relative control.
 for w in struct.unpack('<2I',before):
  assert w>>26 not in (1,2,3,4,5,6,7) and not (w>>26==0 and (w&63) in (8,9))
 image[tramp:tramp+8]=before;struct.pack_into('<II',image,tramp+8,0x08000000|(((addr+8)>>2)&0x3ffffff),0)
 after=struct.pack('<II',0x08000000|((sym[name]>>2)&0x3ffffff),0);d[r+addr-0x80000000:r+addr-0x80000000+8]=after;patches.append([addr,before.hex(),after.hex()])
service=2 if args.poll_service else int(args.service)
struct.pack_into('<I',image,sym['yield_service']-0x80700000,service)
d[r+0x700000:r+0x70f040]=image;st.write(out/'input.sav',h,d);(out/'probe.bin').write_bytes(image)
(out/'build.json').write_text(json.dumps(dict(symbols=sym,patches=patches,service=service,source_state_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(c.encode()).hexdigest(),image_sha256=hashlib.sha256(image).hexdigest()),indent=2));print(sym)
