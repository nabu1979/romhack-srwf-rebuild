"""Reproduce original native SELECT/LOAD/VAB/Partly on private source bytes.
Self-authored instruction model: synchronous CD copy/poll and SPU I/O are
explicit stubs; this is NOT native game execution or audio acceptance.
Run from any cwd after private v002 source/state assets are available.
"""
import sys,struct,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'tools'))
from test_psf_resident_loader import Machine,signed
exe=(P/'private/inputs/ps-f/files/SLPS_017.27').read_bytes();archive=(P/'private/title_trial_v002/extracted/BGM.BIN').read_bytes();snapshot=(P/'private/silent_v002/ram.bin').read_bytes()
code={0x80010000+4*i:w[0]for i,w in enumerate(struct.iter_unpack('<I',exe[2048:]))}
assert hashlib.sha256(exe).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
assert hashlib.sha256(archive).hexdigest()=='e0f07c227848a01d9505ff33c35a5f6d39f3dc463e03a5e2c9f9058d31b6c384'
CTL=0x80145820;RETURN=0x80002000
class NativeMachine(Machine):
 def __init__(self):
  super().__init__(code,0);self.mem=bytearray(snapshot)
 def put(self,a,v,size=4):
  a&=0x1fffffff
  if a+size>len(self.mem):raise ValueError(f'writeoutside {a:x}')
  self.mem[a:a+size]=(v&((1<<(8*size))-1)).to_bytes(size,'little')
 def get(self,a,size=4):
  a&=0x1fffffff
  if a%size:raise ValueError('unaligned')
  if a+size>len(self.mem):raise ValueError(f'readoutside {a:x}')
  return int.from_bytes(self.mem[a:a+size],'little')
 def step(self):
  w=self.code[self.pc];fn=w&63
  if w>>26==0 and fn in (6,7):
   rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31
   if self.pending_load and self.pending_load[0]in(rs,rt):raise ValueError('srav loadhazard')
   value=(signed(self.r[rt]) if fn==7 else self.r[rt])>>(self.r[rs]&31)
   if self.pending_load:self.r[self.pending_load[0]]=self.pending_load[1]
   self.pending_load=None
   if rd:self.r[rd]=value&0xffffffff
   self.executed.append(self.pc);self.pc=self.next_pc;self.next_pc+=4
  else:super().step()
def run(fixed):
 m=NativeMachine();cd=[];copies=[];transfers=[];calls=[]
 if fixed:m.put(0x80110138,struct.unpack_from('<I',archive,364)[0])
 m.put(0x8012d010,1);m.put(0x801501f0,0xffffffe0)
 for off in range(0x118,0x144,4):m.put(CTL+off,0)
 m.put(CTL+0x14a,0,1);m.put(CTL+0x14b,0x80,1);m.put(CTL+0x14c,0xffff,2);m.put(CTL+0x14e,0xffff,2)
 def ret(v=0):m.r[2]=v&0xffffffff;m.pc=m.r[31];m.next_pc=m.pc+4;m.pending_load=None
 def execute(entry,args=()):
  m.pc=entry;m.next_pc=entry+4;m.r[29]=0x801fff00;m.r[31]=RETURN
  for i,v in enumerate(args):m.r[4+i]=v&0xffffffff
  n=0
  while m.pc!=RETURN:
   n+=1
   if n>100000:raise ValueError('boundedrun')
   pc=m.pc
   if pc==0x800573a8:
    off=m.r[6];length=m.get(m.r[29]+16);dst=m.get(m.r[29]+20);data=archive[off:off+length]
    assert len(data)==length
    m.mem[dst&0x1fffffff:(dst&0x1fffffff)+length]=data;cd.append(dict(off=off,length=length,dst=hex(dst)));ret(len(cd))
   elif pc==0x80053adc:
    dst=m.r[5]&0x1fffffff;src=m.r[6]&0x1fffffff;length=m.r[7]
    m.mem[dst:dst+length]=m.mem[src:src+length];copies.append(dict(src=hex(src),dst=hex(dst),length=length));ret(len(copies))
   elif pc in (0x80059b38,0x80053bb8):ret(0)
   elif pc==0x80102578:m.put(0x8012d010,1);ret(1)
   elif pc==0x80102488:
    assert 0x1010<=m.r[4]<0x80000
    ret(m.r[4])
   elif pc==0x801024e8:
    src=m.r[4]&0x1fffffff;length=m.r[5];data=bytes(m.mem[src:src+length]);transfers.append(dict(src=hex(src),length=length,sha256=hashlib.sha256(data).hexdigest()));m.put(0x8012d010,1);ret(length)
   else:
    if pc in (0x80101b38,0x801022f8,0x80101738):calls.append(dict(pc=hex(pc),args=list(m.r[4:7])))
    try:m.step()
    except Exception as e:raise ValueError(f'PC{m.pc:x}: {e}')from e
  return n
 # Native selection calculates archive file read bounds from embedded index.
 m.put(CTL+0xc,49<<16);m.put(CTL+0x149,0,1);select_steps=execute(0x800543e0)
 m.put(CTL+0x14,CTL+0x18);m.put(CTL+0x18,0x01000000);m.put(CTL+0x149,1,1)
 stages=[]
 for i in range(8):
  m.put(CTL+0xc,m.get(m.get(CTL+0x14)));steps=execute(0x800544c8)
  stages.append(dict(command=hex(m.get(CTL+0xc)),steps=steps,load_state=m.get(CTL+0x14a,1),queue=m.get(CTL+0x149,1),pending=m.get(CTL+0x134),bank1=m.get(0x801512a9,1)))
  if m.get(CTL+0x149,1)==0:break
 else:raise AssertionError('load did not terminate')
 return dict(fixed=fixed,select_steps=select_steps,cd=cd,copies=copies,transfers=transfers,native_calls=calls,stages=stages,load_state=m.get(CTL+0x14a,1),pending=m.get(CTL+0x134),bank1=m.get(0x801512a9,1),vab_size=m.get(0x801512c4),load_hazards=m.load_hazards,allocation=hex(m.get(0x8015130c)),stubbed=['CDread synchronous exact bytes','RAMcopy synchronous exact bytes','CDcopy polls immediate success','SPU address/DMA/completed hardware']),m
if __name__ == "__main__":
 out=[]
 for fixed in (False,True):
  r,m=run(fixed);out.append(r)
  if fixed:assert r['load_state']==2 and r['bank1']==1 and r['vab_size']==103536
  else:assert r['load_state']==0 and r['bank1']==0 and r['pending']==71860
  assert not r['load_hazards']
  assert r['transfers']==[dict(src='0x1c4474',length=103536,sha256=hashlib.sha256((P/'private/vab_staging/trial.vb').read_bytes()).hexdigest())]
 print(json.dumps(out,indent=2));(P/'private/native_load_regression.json').write_text(json.dumps(out,indent=2))
