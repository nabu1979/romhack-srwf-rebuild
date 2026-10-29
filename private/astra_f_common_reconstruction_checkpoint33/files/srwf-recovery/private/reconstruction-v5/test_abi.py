"""Execute actual linked reconstructed veneers in the saved delay-aware model."""
if not __debug__:
 raise RuntimeError('Verification requires assertions; Python -O is not supported')
from pathlib import Path
import argparse,json,struct,subprocess,sys
from build_mips import P,FLAGS,suite
sys.path.insert(0,str(suite.ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine,words
NAMES=['srwf_psf_init','srwf_psf_all_key_off','srwf_psf_play','srwf_psf_volume','srwf_psf_stop','srwf_psf_close','srwf_psf_pause','srwf_psf_resume','srwf_native_tick_dispatch','srwf_native_alloc_observe']
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 lock=suite.verify_sources();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
 z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 if suite.sha(z.read_bytes())!=lock['zig_binary_sha256']:raise ValueError('toolchain identity')
 stubs=out/'stubs.S';stubs.write_text('.set noreorder\n.text\n'+''.join(f'.globl {n}_impl\n{n}_impl:\n jr $ra\n nop\n'for n in NAMES))
 ld=out/'test.ld';ld.write_text('SECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }\n')
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local-cache'))
 objects=[]
 for p in [P/'src/native_entry_shims.S',stubs]:
  o=out/(p.stem+'.o');subprocess.run([str(z),'cc',*FLAGS,'-c',str(p),'-o',str(o)],env=env,check=True);objects.append(o)
 elf=out/'abi.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,-e,'+NAMES[0],'-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],env=env,check=True)
 if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('unresolved ABI fixture')
 symbols={f[2]:int(f[0],16)for x in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=x.split())==3}
 b=elf.read_bytes();shoff=struct.unpack_from('<I',b,32)[0];sz,count=struct.unpack_from('<2H',b,46);code={}
 for i in range(count):
  s=struct.unpack_from('<10I',b,shoff+i*sz)
  if s[1]==1 and s[2]&4:code.update(words(b[s[4]:s[4]+s[5]],s[3]))
 rows=[];ret=0x80002000
 for name in NAMES:
  for alignment in [0,4]:
   for value in [0,0xffffffff,7]:
    regs=[0xabc00000+i for i in range(32)];regs[0]=0;regs[4:8]=[3,1,2,0x76543210];regs[28]=0x80145184;regs[29]=0x801fff80+alignment;regs[31]=ret
    m=Machine(code,symbols[name],regs[:]);sp=regs[29]
    for address in range(sp-64,sp+32,4):m.put(address,0x55550000+(address-sp)&0xffffffff)
    above=bytes(m.get(address,1)for address in range(sp,sp+32));callee_calls=0
    for _ in range(100):
     if m.pc==ret:break
     if m.pc==symbols[name+'_impl']:
      callee_calls+=1;assert not m.r[29]%8 and sp-40<=m.r[29]<=sp-32
      assert m.r[4:8]==regs[4:8]
      for address in range(m.r[29],m.r[29]+16,4):m.put(address,0xeeeeeeee)
      m.r[28]=0x80112344;m.r[2]=value;m.pc=m.r[31];m.next_pc=m.pc+4
     else:m.step()
    else:raise AssertionError('bounded veneer execution')
    assert callee_calls==1 and m.r[29]==sp and m.r[28]==regs[28] and m.r[31]==ret and m.r[2]==value
    assert m.r[16:24]==regs[16:24] and m.r[30]==regs[30]
    assert bytes(m.get(address,1)for address in range(sp,sp+32))==above
    assert not m.load_hazards
    rows.append(dict(entry=name,incoming_sp_mod8=alignment,return_value=value,instructions=len(m.executed),load_hazards=0))
 report=dict(status='PASS_RECONSTRUCTED_NATIVE_VENEER_ABI',cases=rows,case_count=len(rows),source_sha256=suite.sha((P/'src/native_entry_shims.S').read_bytes()),linked_elf_sha256=suite.sha(b),limits=['Actual veneer instructions; _impl callee is an explicit stub to stress arguments, stack home, GP clobber and returns.','Not full game C entry/allocator/tick/loader or physical interrupt execution.','No media or native hook installation performed.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='cases'},indent=2))
if __name__=='__main__':main()
