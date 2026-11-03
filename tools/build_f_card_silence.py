#!/usr/bin/env python3
"""Build a SAVE_CLOCK01-specific card silence adapter; no media or state edits."""
import argparse,hashlib,json,os,struct,subprocess
from pathlib import Path
from build_f_skip_input_probe import verify_fixed_gp

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('workspace','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False)
 repo=Path(__file__).resolve().parents[1];src=repo/'driver/skip/f_card_silence.c'
 z=a.workspace/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
 env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(out/'cache'),ZIG_LOCAL_CACHE_DIR=str(out/'local'))
 subprocess.run([str(z),'cc',*flags,'-c',str(src),'-o',str(out/'adapter.o')],env=env,check=True)
 (out/'adapter.ld').write_text('SECTIONS { . = 0x805c3000; .text : { *(.text*) } .data : { *(.data*) } .bss : { *(.bss*) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }')
 subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-nostdlib','-Wl,-e,f_save_silent','-Wl,-T,'+str(out/'adapter.ld'),str(out/'adapter.o'),'-o',str(out/'adapter.elf')],env=env,check=True)
 if subprocess.check_output(['nm','-u',str(out/'adapter.elf')]).strip():raise ValueError('undefined symbols')
 data=(out/'adapter.elf').read_bytes();off=struct.unpack_from('<I',data,32)[0];ent,n,_=struct.unpack_from('<HHH',data,46);sections=[struct.unpack_from('<10I',data,off+i*ent) for i in range(n)];sections=[s for s in sections if s[2]&2 and s[5]]
 end=max(s[3]+s[5] for s in sections)
 if end>0x805c4000:raise ValueError('adapter outside reserved padding')
 image=bytearray(end-0x805c3000)
 for s in sections:
  if s[2]&4:verify_fixed_gp(data[s[4]:s[4]+s[5]])
  if s[1]!=8:image[s[3]-0x805c3000:s[3]-0x805c3000+s[5]]=data[s[4]:s[4]+s[5]]
 (out/'adapter.bin').write_bytes(image)
 sy={x[2]:int(x[0],16) for l in subprocess.check_output(['nm','-n',str(out/'adapter.elf')],text=True).splitlines() if len(x:=l.split())==3}
 trampoline=sy['f_directory_native']-0x805c3000
 if struct.unpack_from('<4I',image,trampoline)!=(0x27bdffc0,0x00803025,0x08015940,0):raise ValueError('directory trampoline ABI')
 report=dict(base=0x805c3000,symbols=sy,sha256=hashlib.sha256(image).hexdigest(),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),code_ranges=[[s[3],s[3]+s[5]] for s in sections if s[2]&4],zero_ranges=[[s[3],s[3]+s[5]] for s in sections if s[1]==8],hooks=[[0x8012802c,0x8006a880,sy['f_save_silent']],[0x800564f8,0x27bdffc0,0x08000000|((sy['f_directory_silent']>>2)&0x3ffffff)],[0x800564fc,0x00803021,0]],limits=['Only the pinned MOVIE01 ABI and explicitly reserved skip padding.','Silence fallback; continuous playback during synchronous BIOS saving is not implemented.'])
 (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
