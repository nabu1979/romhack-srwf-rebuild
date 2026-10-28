"""Original F Flush on explicit synthetic RAM/SPU registers; not emulator audio."""
from pathlib import Path
import sys,struct,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from test_psf_resident_loader import Machine,signed,words
EXE=Path(__file__).resolve().parents[2]/'private/inputs/ps-f/files/SLPS_017.27'
RETURN=0x80002000
class Native(Machine):
 def __init__(self):
  b=EXE.read_bytes();assert hashlib.sha256(b).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
  super().__init__(words(b[2048:],0x80010000),0);self.mem=bytearray(0x800000);self.mem[0x10000:0x10000+len(b)-2048]=b[2048:];self.mmio={};self.io=[]
 def get(self,a,size=4):
  p=a&0x1fffffff
  if 0x1f801c00<=p<0x1f801e00:return self.mmio.get((p,size),0)
  if p+size>len(self.mem) or p%size:raise ValueError('invalid read '+hex(a))
  return int.from_bytes(self.mem[p:p+size],'little')
 def put(self,a,v,size=4):
  p=a&0x1fffffff;v&=(1<<(size*8))-1
  if 0x1f801c00<=p<0x1f801e00:self.mmio[p,size]=v;self.io.append((p,size,v));return
  if p+size>len(self.mem) or p%size:raise ValueError('invalid write '+hex(a))
  self.mem[p:p+size]=v.to_bytes(size,'little')
 def step(self):
  w=self.code[self.pc];fn=w&63
  if w>>26==0 and fn in (6,7,17,19,25,26,27):
   rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;x=self.r[rs];y=self.r[rt]
   assert not(self.pending_load and self.pending_load[0]in(rs,rt))
   if fn==17:self.hi=x
   elif fn==19:self.lo=x
   elif fn==25:
    product=x*y;self.lo=product&0xffffffff;self.hi=(product>>32)&0xffffffff
   elif fn in (26,27):
    if fn==26:x=signed(x);y=signed(y)
    assert y
    q=abs(x)//abs(y)*(1 if x*y>=0 else -1);self.lo=q&0xffffffff;self.hi=(x-q*y)&0xffffffff
   else:
    val=(signed(y) if fn==7 else y)>>(x&31)
    self.r[rd]=val&0xffffffff
   pc=self.pc;self.code[pc]=0
   try:super().step()
   finally:self.code[pc]=w
  else:super().step()
 def run(self,entry=0x800fdcc8,args=()):
  self.pc=entry;self.next_pc=entry+4;self.pending_load=None;self.r[29]=0x801ff000;self.r[31]=RETURN;self.io=[];n=0
  for i,v in enumerate(args):
   if i<4:self.r[4+i]=v
   else:self.put(self.r[29]+16+4*(i-4),v)
  while self.pc!=RETURN:
   n+=1
   if n>100000:raise RuntimeError('instruction bound')
   try:self.step()
   except Exception as e:raise RuntimeError(hex(self.pc),hex(self.code.get(self.pc,0)))from e
  return n
if __name__=='__main__':
 m=Native();m.put(0x80150fa0,0x35,1)
 for off,value in [(0,100),(2,200),(4,610),(8,0x27ff),(10,0xd02b)]:m.put(0x80150fc0+off,value,2)
 print('steps',m.run());print(m.io);print('dirty',m.get(0x80150fa0,1))
