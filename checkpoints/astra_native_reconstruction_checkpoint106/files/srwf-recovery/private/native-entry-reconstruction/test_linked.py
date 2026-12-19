"""Final-linked native instruction regression. Synthetic RAM, real linked C/ASM.
No live RAM export, media writes or hardware/audio claim. BIOS IRQ endpoints are
explicit stubs; native ABI callbacks may be probes or original instructions.
"""
from pathlib import Path
import sys,struct,json,hashlib,collections,time,argparse
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine,signed,words
class Counter:
 def __init__(self):self.n=0;self.last=collections.deque(maxlen=32)
 def append(self,v):self.n+=1;self.last.append(v)
 def __len__(self):return self.n
class VM(Machine):
 def __init__(self,build):
  self.build=build;self.meta=json.loads((build/'build.json').read_text());self.sy=self.meta['symbols']
  core=(build/'FCORE.BIN').read_bytes();self.original=(ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
  assert hashlib.sha256(self.original).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
  code=words(self.original[2048:],0x80010000)
  for lo,hi in self.meta['code_ranges']:code.update(words(core[lo-0x80200000:hi-0x80200000],lo))
  super().__init__(code,0,[0]*32);self.ram=bytearray(8*1024*1024);self.ram[0x10000:0x10000+len(self.original)-2048]=self.original[2048:];self.ram[0x200000:0x200000+len(core)]=core
  self.executed=Counter();self.writes=Counter();self.irq=1;self.hooks={};self.calls=[]
 def offset(self,a,n):
  if 0x80000000<=a and a+n<=0x80800000:return a-0x80000000
  if 0xa0000000<=a and a+n<=0xa0800000:return a-0xa0000000
  raise ValueError(('outside syntheticRAM',hex(a),n,hex(self.pc)))
 def get(self,a,size=4):
  assert a%size==0,('unaligned',hex(a),size,hex(self.pc))
  o=self.offset(a,size);return int.from_bytes(self.ram[o:o+size],'little')
 def put(self,a,v,size=4):
  assert a%size==0,("unaligned store",hex(a),size,hex(self.pc))
  o=self.offset(a,size);self.ram[o:o+size]=(v&((1<<(size*8))-1)).to_bytes(size,'little')
 def step(self):
  w=self.code[self.pc];op=w>>26;fn=w&63;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
  special=op==0 and fn in(6,7,17,19,25,26,27)
  if op in(34,38,42,46):
   a=(self.r[rs]+signed(w&65535,16))&0xffffffff;n=a&3;base=a&~3;v=self.r[rt];new_load=None
   if self.pending_load and self.pending_load[0]==rs:self.load_hazards.append((self.pc,rs))
   if op in(34,38):
    if self.pending_load and self.pending_load[0]==rt:v=self.pending_load[1]
    mem=self.get(base)
    if op==34:shift=(3-n)*8;v=(v&((1<<shift)-1))|(mem<<shift)
    else:shift=n*8;v=(v&(0xffffffff<<((4-n)*8)))|(mem>>shift)
    new_load=(rt,v&0xffffffff)
   else:
    if self.pending_load and self.pending_load[0]==rt:self.load_hazards.append((self.pc,rt))
    if op==42:
     for i in range(n+1):
      byte=(v>>((3-n+i)*8))&255;self.put(base+i,byte,1);self.writes.append((base+i,1,byte))
    else:
     for i in range(n,4):
      byte=(v>>((i-n)*8))&255;self.put(base+i,byte,1);self.writes.append((base+i,1,byte))
   if self.pending_load and self.pending_load[0]:self.r[self.pending_load[0]]=self.pending_load[1]
   self.pending_load=new_load;self.executed.append(self.pc);self.pc,self.next_pc=self.next_pc,(self.next_pc+4)&0xffffffff
  elif special or op==16:
   reads=[];value=None;dest=rd;new_load=None
   if op==16:
    assert rs==0 and rd==12;new_load=(rt,0x401 if self.irq else 0);dest=0
   elif fn in(6,7):reads=[rs,rt];value=(signed(self.r[rt])if fn==7 else self.r[rt])>>(self.r[rs]&31)
   elif fn in(17,19):
    reads=[rs];dest=0
    if fn==17:self.hi=self.r[rs]
    else:self.lo=self.r[rs]
   elif fn==25:
    reads=[rs,rt];dest=0;product=self.r[rs]*self.r[rt];self.lo=product&0xffffffff;self.hi=product>>32
   else:
    reads=[rs,rt];dest=0;a,b=(signed(self.r[rs]),signed(self.r[rt]))if fn==26 else(self.r[rs],self.r[rt]);assert b
    q=abs(a)//abs(b)*(1 if(a>=0)==(b>=0)else -1);self.lo=q&0xffffffff;self.hi=(a-q*b)&0xffffffff
   if self.pending_load:
    n,v=self.pending_load
    if n and n in reads:self.load_hazards.append((self.pc,n))
    if n and n!=dest:self.r[n]=v
   if dest:self.r[dest]=value&0xffffffff
   self.pending_load=new_load;self.r[0]=0;self.executed.append(self.pc);self.pc,self.next_pc=self.next_pc,(self.next_pc+4)&0xffffffff
  else:super().step()
 def stub_return(self,value=0):
  assert self.pending_load is None
  ra=self.r[31]
  for r in [1,*range(2,16),24,25]:self.r[r]=0xcafe0000+r
  self.r[2]=value&0xffffffff;self.pc=ra;self.next_pc=ra+4
 def call(self,name,args=(),align=4,limit=200000000):
  entry=self.sy[name]if isinstance(name,str)else name;self.pc=entry;self.next_pc=entry+4;self.pending_load=None
  self.r[28]=0x80145184;self.r[29]=0x807ff000+align;self.r[31]=0x80002000
  before=self.r[:];start=len(self.executed);t=time.time()
  for i,v in enumerate(args):
   if i<4:self.r[4+i]=v&0xffffffff
   else:self.put(self.r[29]+16+(i-4)*4,v)
  while self.pc!=0x80002000:
   if len(self.executed)-start>=limit:raise RuntimeError(('limit',name,hex(self.pc)))
   if self.pc in self.hooks:self.hooks[self.pc](self)
   elif self.pc in(0x8010f68c,0x8010f69c):
    assert self.r[28]==0x80145184
    old=self.irq;self.irq=int(self.pc==0x8010f69c);self.stub_return(old if not self.irq else 0)
   else:self.step()
  assert not self.load_hazards,(name,self.load_hazards[:20])
  assert self.r[29]==before[29]and self.r[28]==before[28]and self.r[16:24]==before[16:24]and self.r[30]==before[30],('ABI',name)
  row=dict(entry=str(name),result=signed(self.r[2]),instructions=len(self.executed)-start,seconds=round(time.time()-t,3),sp_mod8=align)
  self.calls.append(row);print(row,flush=True);return signed(self.r[2])
 def bytes(self,a,n):return bytes(self.ram[self.offset(a,n):self.offset(a,n)+n])

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,default=P/'build-01');ap.add_argument('--boot-only',action='store_true');a=ap.parse_args();m=VM(a.build)
 assert m.call('srwf_psf_init')==1
 print('BOOT PASS',m.meta['resident_sha256'],flush=True)
 (a.build/'native-instruction-boot.json').write_text(json.dumps(dict(status='PASS_ACTUAL_LINKED_INIT_IN_SYNTHETIC_VM',calls=m.calls,sha256=m.meta['resident_sha256'],limitations=['Synthetic MIPS-I interpreter not emulator/hardware','Boot init only; lifecycle/audio separate']),indent=2)+'\n')
if __name__=='__main__':main()
