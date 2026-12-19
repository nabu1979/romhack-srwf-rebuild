import sys,random,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace_entry_gate_codegen import *
from test_psf_resident_loader import Machine,words
# Synthetic original branch/save words only; not evidence of real preimages.
BR=0x10430082;DELAY=0xafb00010;CHAIN=0x80200100
image,a=generate(BR,DELAY,CHAIN)
class Probe(Machine):
 def step(self):
  w=self.code[self.pc]
  if w>>26==16:
   assert w==0x400b6000
   self.code[self.pc]=(9<<26)|(11<<16)|0x404 # modeled SR, full value below
   pc=self.pc;super().step();self.r[11]=0x40000404;self.code[pc]=w
  else:super().step()
 def get(self,address,size=4):
  assert not 0x1f800000<=address<0x20000000,'MMIO forbidden'
  return super().get(address,size)
count=0;worst=0;minimum=0xffffffff
for site in [1,5]:
 for sp in [0x8012ea74,0x8012ea70]:
  for busy in [0,1]:
   for armed in [0,1]:
    for n in [0,1,127,128]:
     for seed in range(4):
      rng=random.Random(seed);r=[rng.getrandbits(32) for _ in range(32)];r[0]=0;r[29]=sp;r[2]=busy;r[3]=1
      m=Probe(words(image[:len(a.rows)*4],BASE),a.labels['busy_entry' if site==1 else 'tail_entry'],r)
      m.hi=0x12345678;m.lo=0x87654321
      for q in range(sp-256,sp+64,4):m.put(q,0)
      m.put(META,n);m.put(META+4,armed);m.put(BUSY,busy);m.put(DISPATCH,777)
      for q in range(BUFFER,BUFFER+2048,4):m.put(q,0xdeadbeef)
      for _ in range(2000):
       if m.pc in [CHAIN,0x800fa9b4,0x800fabb8]:break
       minimum=min(minimum,m.r[29]);m.step()
      else:raise AssertionError('nontermination')
      assert m.r==r,(site,sp,busy,armed,n,[(i,x,r[i])for i,x in enumerate(m.r)if x!=r[i]])
      assert (m.hi,m.lo)==(0x12345678,0x87654321)
      assert not m.load_hazards,m.load_hazards
      enabled=bool(armed or (site==1 and busy==1));capture=enabled and n<128
      assert m.get(META)==n+capture
      if capture:assert [m.get(BUFFER+16*n+4*i) for i in range(4)]==[site,busy,777,0x40000404]
      assert m.get(BUSY)==busy and m.get(DISPATCH)==777
      assert m.pc==(CHAIN if site==5 else (0x800fabb8 if busy else 0x800fa9b4))
      allowed=lambda addr:sp-180<=addr<sp or (site==1 and addr==sp+16) or META<=addr<META+8 or (capture and BUFFER+16*n<=addr<BUFFER+16*n+16)
      assert all(allowed(addr)for addr,_,_ in m.writes)
      worst=max(worst,len(m.executed));count+=1
report=dict(status='synthetic instruction-model only; real original and media not yet authenticated',cases=count,code_bytes=len(a.rows)*4,max_instructions=worst,max_added_stack_bytes=180,minimum_test_sp=hex(minimum),no_timer_mmio=True,new_irq=False,game_runtime_verified=False)
Path(__file__).with_name('entry-gate-synthetic-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
