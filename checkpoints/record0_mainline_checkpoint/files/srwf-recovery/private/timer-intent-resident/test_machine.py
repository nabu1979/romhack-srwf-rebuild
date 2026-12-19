"""Execute actual linked MIPS shadow C; no audio/native functions are mocked."""
import json,struct,random
from pathlib import Path
from service_wrapper import *
from test_psf_resident_loader import Machine,words
here=Path(__file__).parent;b=(here/'candidate/FCORE.BIN').read_bytes();info=json.loads((here/'candidate/build.json').read_text());sy=info['shadow_symbols'];RET=0x80002000
class Probe(Machine):
 def __init__(self):
  r=[0]*32;r[29]=TOP-16;r[31]=RET
  code={}
  for lo,hi in info['contract']['code_ranges']:code.update(words(b[lo-0x80200000:hi-0x80200000],lo))
  super().__init__(code,sy['ir_service'],r)
  for i,v in enumerate(b):self.put(0x80200000+i,v,1)
  for a in range(TOP-8192,TOP,4):self.put(a,0xa5a5a5a5)
  self.setup();self.maxcount=0
 def setup(self):
  for off,val in [(0,1),(4,1),(8,1),(16,0),(20,1)]:self.put(0x8020c800+off,val)
  for addr,val in [(0x8020a624,1),(0x8020a480,1),(0x8020a494,1),(0x80209f30,0x80209f50)]:self.put(addr,val)
  p=0x80209f50
  for off,val in [(0,0x802050c8),(4,20032),(8,44100),(12,383374),(16,1977809),(20,1997),(24,12|(21<<16)),(52,3113),(56,371),(60,383028),(312,1),(732,0x53545031),(744,0)]:self.put(p+off,val)
  self.put(p+340,1,1);self.put(p+740,0,1)
 def step(self):
  w=self.code[self.pc];op=w>>26;fn=w&63;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31
  if op in (34,38,42,46):
   imm=w&65535;addr=(self.r[rs]+(imm-65536 if imm&32768 else imm))&0xffffffff;k=addr&3;aligned=addr&~3;mem=self.get(aligned);old=self.r[rt]
   if self.pending_load and self.pending_load[0]==rt:old=self.pending_load[1]
   newload=None
   if op==34:newload=(rt,((old&(0x00ffffff>>(8*k)))|(mem<<(24-8*k)))&0xffffffff)
   elif op==38:newload=(rt,((old&((0xffffff00<<(24-8*k))&0xffffffff))|(mem>>(8*k)))&0xffffffff)
   elif op==42:
    val=((mem&((0xffffff00<<(8*k))&0xffffffff))|(old>>(24-8*k)))&0xffffffff;self.put(aligned,val);self.writes.append((aligned,4,val))
   else:
    val=((mem&(0x00ffffff>>(24-8*k)))|(old<<(8*k)))&0xffffffff;self.put(aligned,val);self.writes.append((aligned,4,val))
   if self.pending_load:
    reg,value=self.pending_load
    if reg==rs:self.load_hazards.append((self.pc,reg))
    self.r[reg]=value
   self.pending_load=newload;self.executed.append(self.pc);self.pc,self.next_pc=self.next_pc,self.next_pc+4;return
  if op==0 and fn in (25,27,6,7,17,19):
   x,y=self.r[rs],self.r[rt];writes={}
   if fn==25:z=x*y;self.lo=z&0xffffffff;self.hi=z>>32
   elif fn==27:assert y;self.lo=x//y;self.hi=x%y
   elif fn==6:writes[rd]=y>>(x&31)
   elif fn==7:writes[rd]=((y if y<0x80000000 else y-0x100000000)>>(x&31))&0xffffffff
   elif fn==17:self.hi=x
   elif fn==19:self.lo=x
   if self.pending_load:
    reg,value=self.pending_load
    if reg in (rs,rt):self.load_hazards.append((self.pc,reg))
    if reg not in writes:self.r[reg]=value
   for reg,val in writes.items():
    if reg:self.r[reg]=val
   self.pending_load=None;self.executed.append(self.pc);self.pc,self.next_pc=self.next_pc,self.next_pc+4;return
  super().step()
 def service(self):
  self.pc=sy['ir_service'];self.next_pc=self.pc+4;self.r[29]=TOP-16;self.r[31]=RET;self.pending_load=None;start=len(self.executed)
  for _ in range(200000):
   if self.pc==RET:break
   self.step()
  else:raise AssertionError('service bound')
  used=len(self.executed)-start;self.maxcount=max(self.maxcount,used)
  assert not self.load_hazards,self.load_hazards[:3]
  for addr,size,val in self.writes:assert 0x80210000<=addr<TOP,hex(addr)
  return used
m=Probe();m.service();state=sy['ir_state'];assert m.get(state)==1 and m.get(state+8)==1
for i in range(1,81):m.put(0x8020c810,i*16);m.service()
assert m.get(state+16)>0 and m.get(state+20)>0 and m.get(state+32)==0
m.put(0x8020c800,0);m.service();assert m.get(state)==0 and m.get(state+12)==1
# Rejected metadata never starts; no writes outside own shadow/stack.
n=Probe();n.put(0x80209f50+732,0);n.service();assert n.get(state+8)==0
print(json.dumps({'actual_mips_services':83,'pass':True,'produced':m.get(state+16),'popped':m.get(state+20),'max_instructions':m.maxcount,'lowest_stack_write':hex(min(a for a,s,v in m.writes if STACK<=a<TOP)),'no_native_or_mmio_writes':True},indent=2))
