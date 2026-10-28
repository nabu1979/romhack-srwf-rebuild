"""Synthetic MIPS memory-only execution of authenticated counter helpers.
Does not access host/emulator hardware, install hooks, or activate a timer.
"""
from pathlib import Path
import sys,struct,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from test_psf_resident_loader import Machine,words
from census import SHA
EXE=Path(__file__).resolve().parents[3]/'srwf-recovery/private/v006/files/SLPS_017.27'
b=EXE.read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
start,end=0x8010f73c,0x8010f8a8
code=words(b[start-0x80010000+2048:end-0x80010000+2048],start)
def run(entry,idx,mode=0,target=0x3456):
 m=Machine(code,entry,[0]*32);m.r[4]=0xf2000000|idx;m.r[5]=target;m.r[6]=mode;m.r[31]=0x80001000
 for a in range(0x80145154,0x80145170,4):m.put(a,struct.unpack_from('<I',b,a-0x80010000+2048)[0])
 for a in range(0x1f801100,0x1f801130,4):m.put(a,0xaaaa5555)
 m.put(0x1f801074,0x408)
 for n in range(1000):
  if m.pc==0x80001000:break
  m.step()
 else:raise AssertionError('not bounded')
 assert not m.load_hazards,m.load_hazards
 return m
cases=[]
for idx in range(4):
 for mode in [0,1,0x10,0x11,0x1000,0x1001,0x1010,0x1011]:
  m=run(0x8010f73c,idx,mode)
  if idx<3:
   value=(0x48|(0x1 if idx<2 and mode&0x10 else 0)|(0x100 if idx<2 and not mode&1 else 0)|(0x200 if idx==2 and not mode&1 else 0)|(0x10 if mode&0x1000 else 0))
   assert m.writes==[(0x1f801104+idx*16,2,0),(0x1f801108+idx*16,2,0x3456),(0x1f801104+idx*16,2,value)],m.writes
   assert m.r[2]==1
  else:assert m.writes==[] and m.r[2]==0
  cases.append(dict(helper='configure',index=idx,argument_mode=hex(mode),writes=len(m.writes),passed=True))
for idx in range(4):
 m=run(0x8010f874,idx)
 assert m.writes==([(0x1f801100+16*idx,2,0)]if idx<3 else [])
 assert m.r[2]==int(idx<3)
 cases.append(dict(helper='reset_count',index=idx,passed=True))
 for entry,label in [(0x8010f810,'enable_mask'),(0x8010f840,'disable_mask')]:
  m=run(entry,idx);bit=[0x10,0x20,0x40,1][idx];expected=0x408|bit if label=='enable_mask' else 0x408&~bit
  assert m.writes==[(0x1f801074,4,expected)],m.writes
  cases.append(dict(helper=label,index=idx,passed=True))
r=dict(status='PASS',scope='44 authenticated instruction executions in synthetic memory model; no live timer/IRQ use established',original_sha256=SHA,cases=cases,range_sha256=hashlib.sha256(b[start-0x80010000+2048:end-0x80010000+2048]).hexdigest())
Path(__file__).with_name('helper-tests.json').write_text(json.dumps(r,indent=2)+'\n');print(r['scope'])
