"""Independent MIPS-I wrapper ABI/instruction regression; synthetic RAM/MMIO.
Build uses existing identity-checked pinned compiler. No media/runtime activation.
"""
from pathlib import Path
import hashlib,json,os,struct,subprocess,sys
from test_native_flush import Observed,ROOT,KON,KOF
P=Path(__file__).resolve().parent;D=P.parent
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'))
from build_mips import FLAGS,suite
from mips import opcode_scan

STUBS=r'''
#include <stdint.h>
volatile uint32_t callback_log[32];
#define SMASH() __asm__ volatile( \
".set push\n\t.set noat\n\tli $1,0xA101A101\n\tli $2,0xA202A202\n\tli $3,0xA303A303\n\t" \
"li $4,0xA404A404\n\tli $5,0xA505A505\n\tli $6,0xA606A606\n\tli $7,0xA707A707\n\t" \
"li $8,0xA808A808\n\tli $9,0xA909A909\n\tli $10,0xAA10AA10\n\tli $11,0xAB11AB11\n\t" \
"li $12,0xAC12AC12\n\tli $13,0xAD13AD13\n\tli $14,0xAE14AE14\n\tli $15,0xAF15AF15\n\t" \
"li $24,0xB824B824\n\tli $25,0xB925B925\n\tli $28,0xBC28BC28\n\t.set pop\n\t" \
: : : "$1","$2","$3","$4","$5","$6","$7","$8","$9","$10","$11","$12","$13","$14","$15","$24","$25","$28");
static uint32_t sp(void){uint32_t r;__asm__ volatile("move %0,$sp":"=r"(r));return r;}
void rra_wrap_enter(void){callback_log[0]++;callback_log[1]=sp()&7;SMASH();}
void rra_wrap_emit(unsigned kind,uint32_t mask){uint32_t n=callback_log[2]++;callback_log[3+n*3]=kind;callback_log[4+n*3]=mask;callback_log[5+n*3]=sp()&7;SMASH();}
void rra_wrap_leave(void){callback_log[12]++;callback_log[13]=sp()&7;SMASH();}
'''

def build(out):
 out.mkdir(parents=True,exist_ok=False);lock=suite.verify_sources()
 z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
 stub=out/'callback_stubs.c';stub.write_text(STUBS)
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(out/'cache-local'))
 objs=[]
 for src in [D/'rr0_native_wrappers.S',stub]:
  obj=out/(src.stem+'.o');objs.append(obj)
  subprocess.run([str(z),'cc',*FLAGS,'-c',str(src),'-o',str(obj)],env=env,check=True)
 ld=out/'wrappers.ld';ld.write_text('ENTRY(rra_native_flush_wrapper)\nSECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .got : { *(.got*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) } }\n')
 elf=out/'wrappers.elf'
 subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-T,'+str(ld),*map(str,objs),'-o',str(elf)],env=env,check=True)
 assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
 sy={f[2]:int(f[0],16)for l in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=l.split())==3}
 b=elf.read_bytes();shoff=struct.unpack_from('<I',b,32)[0];ents,n,strings=struct.unpack_from('<HHH',b,46)
 rows=[struct.unpack_from('<10I',b,shoff+i*ents)for i in range(n)]
 return dict(sha=lock['zig_binary_sha256'],elf=elf,bytes=b,symbols=sy,sections=rows,objects=[dict(path=x.name,**opcode_scan(x))for x in objs])

def machine(meta,voice,align,patched=False):
 m=Observed();mask=(1<<voice)|(1<<((voice+7)%24));kof=1<<((voice+13)%24);m.fixture(mask,kof)
 for v in (voice,(voice+7)%24):
  m.put(0x80150FA0+v,0x35,1)
  for off,x in [(0,100+v),(2,200+v),(4,1024),(6,0x2000),(8,0x27FF),(10,0xC000)]:m.put(0x80150FC0+v*16+off,x,2)
 m.callback_targets=set(meta['symbols'][x]for x in('rra_wrap_enter','rra_wrap_emit','rra_wrap_leave'))if patched else set();m.abi_arguments=[];m.callback_clobber_checks=0
 m.r=[(0xCC000000+i*0x10101)&0xffffffff for i in range(32)];m.r[0]=0;m.r[28]=0x80145184
 # Native.run sets this exact stack value to preserve all other harness behavior.
 # Temporarily override by placing a stack-setting trampoline at a local PC.
 from native_flush import words
 if patched:
  for r in meta['sections']:
   if r[2]&2 and r[5]:
    assert r[3]>=0x80200000 and r[3]+r[5]<0x80300000
    blob=meta['bytes'][r[4]:r[4]+r[5]] if r[1]==1 else bytes(r[5])
    m.mem[r[3]&0x1fffffff:(r[3]&0x1fffffff)+len(blob)]=blob
    if r[2]&4:m.code.update(words(blob,r[3]))
  for pc in(0x800FE088,0x800FE0A8):m.code[pc]=0x0C000000|((meta['symbols']['rra_native_emit_wrapper']>>2)&0x3ffffff)
  m.code[0x800FA9BC]=0x0C000000|((meta['symbols']['rra_native_flush_wrapper']>>2)&0x3ffffff)
 return m

def run(m,entry,align):
 # Direct harness call with same instruction/return bound as Native.run, but
 # supplied stack alignment. No C/ASM callback bodies are intercepted.
 from native_flush import RETURN
 m.pc=entry;m.next_pc=entry+4;m.pending_load=None;m.r[29]=0x801FEF00+align;m.r[31]=RETURN;m.io=[]
 before=m.r[:];n=0;callback_returns=set()
 while m.pc!=RETURN:
  n+=1
  if n>100000:raise RuntimeError(('instruction bound',hex(m.pc)))
  if m.pc in(0x800FDCC8,0x800FE478):m.abi_arguments.append((m.pc,m.r[4:8]))
  if m.pc in callback_returns:
   assert m.r[28]==0xBC28BC28 and m.r[2:4]==[0xA202A202,0xA303A303],('callback failed to clobber GP/v0/v1',hex(m.pc))
   m.callback_clobber_checks+=1;callback_returns.remove(m.pc)
  w=m.code[m.pc]
  if w>>26==3:
   target=((m.pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
   if target in m.callback_targets:callback_returns.add(m.pc+8)
  m.step()
 assert not callback_returns
 assert not m.load_hazards,m.load_hazards
 assert m.r[29]==before[29],('SP',hex(m.r[29]),hex(before[29]))
 assert m.r[28]==before[28],('GP',hex(m.r[28]),hex(before[28]))
 assert m.r[16:24]==before[16:24]and m.r[30]==before[30],('callee saved',m.r[16:24],before[16:24])
 return n

def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'wrapper-build');a=ap.parse_args();meta=build(a.out.resolve());cases=[]
 for align in(0,4):
  for voice in range(24):
   ref=machine(meta,voice,align);rn=run(ref,0x800FDCC8,align)
   m=machine(meta,voice,align,True);n=run(m,meta['symbols']['rra_native_flush_wrapper'],align)
   assert m.abi_arguments==ref.abi_arguments,('original ABI args',m.abi_arguments,ref.abi_arguments)
   assert m.callback_clobber_checks==4
   assert m.io==ref.io,('SPU writes',align,voice,m.io,ref.io)
   assert m.r[2:4]==ref.r[2:4],('native return outputs',align,voice,m.r[2:4],ref.r[2:4])
   log=meta['symbols']['callback_log'];rd=lambda i:m.get(log+4*i)
   assert [rd(i)for i in (0,1,2,12,13)]==[1,0,2,1,0]
   mask=(1<<voice)|(1<<((voice+7)%24));kof=1<<((voice+13)%24)
   assert [rd(i)for i in range(3,9)]==[0,kof,0,1,mask&~kof,0]
   # Original mutable native RAM matches byte-for-byte through trigger cleanup.
   assert m.mem[0x150A80:0x1512C0]==ref.mem[0x150A80:0x1512C0]
   cases.append(dict(voice=voice,sp_mod8=align,instructions=n,original_instructions=rn,outputs_equal=True,mmio_equal=True,load_hazards=0))
 # Execute actual patched ordinary tick callsite once at each incoming alignment;
 # no score owner is active, so native tick naturally unlocks and returns.
 for align in(0,4):
  ref=machine(meta,0,align);ref.put(0x801501EC,0);ref.put(0x80150A78,0,2);run(ref,0x800FA978,align)
  m=machine(meta,0,align,True);m.put(0x801501EC,0);m.put(0x80150A78,0,2);run(m,0x800FA978,align)
  assert m.io==ref.io and m.get(0x801501EC)==0
 report=dict(status='PASS_INDEPENDENT_MIPS1_NATIVE_WRAPPER_ABI',source_sha256=hashlib.sha256((D/'rr0_native_wrappers.S').read_bytes()).hexdigest(),elf_sha256=hashlib.sha256(meta['bytes']).hexdigest(),toolchain_sha256=meta['sha'],cases=len(cases),patched_ordinary_tick_cases=2,voices=24,stack_alignments=[0,4],callbacks='Compiled C observers deliberately clobber caller registers, GP, v0/v1; preserve O32 callee registers',native_return_outputs_preserved=True,original_argument_forwarding=True,actual_callback_clobber_checks=48*4,original_native_mmio_identical=True,native_mutable_ram_identical=True,load_hazards=0,kernel_registers_used=False,opcode_scan=meta['objects'],detail=cases,limits=['Original native Flush/helper instructions with synthetic RAM/MMIO; not emulator hardware or timing','Observer C bodies are explicit adversarial stubs, not full adapter integration','Only isolated private authored files changed; no media, GUI, upload or production adoption'])
 (P/'wrapper-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='detail'},indent=2))
if __name__=='__main__':main()
