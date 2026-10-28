import random,json
from pathlib import Path
from heartbeat_codegen import generate
from test_psf_resident_loader import Machine,words
BASE=0x80270000;STATE=0x80271000;RETURN=0x80001000
blob,a=generate(BASE,STATE)
class Check(Machine):
 def get(self,address,size=4):
  assert not 0x1f800000<=address<0x20000000, 'MMIO read'
  return super().get(address,size)
count=worst=0
for enabled in [0,1,2]:
 for match in [False,True]:
  for busy in [0,1]:
   for ticks in [0,1,0xfffffffe,0xffffffff]:
    for seed in range(4):
     rng=random.Random(seed);r=[rng.getrandbits(32)for _ in range(32)];r[0]=0;r[29]=0x8012ea70;r[31]=RETURN
     m=Check(words(blob,BASE),BASE,r);m.hi=123;m.lo=456
     for q in range(r[29]-16,r[29],4):m.put(q,0)
     values=[enabled,9,9 if match else 8,busy,ticks]
     for i,v in enumerate(values):m.put(STATE+4*i,v)
     m.writes.clear()
     for _ in range(100):
      if m.pc==RETURN:break
      m.step()
     else:raise AssertionError('nontermination')
     assert m.r==r and (m.hi,m.lo)==(123,456)
     assert not m.load_hazards,m.load_hazards
     live=enabled==1 and match and not busy
     expect=min(ticks+1,0xffffffff)if live else ticks
     assert [m.get(STATE+4*i)for i in range(5)]==values[:4]+[expect]
     allowed=set(range(r[29]-16,r[29],4))|({STATE+12,STATE+16}if live else set())
     assert all(addr in allowed for addr,_,_ in m.writes)
     worst=max(worst,len(m.executed));count+=1
report={'cases':count,'code_bytes':len(blob),'max_instructions':worst,'extra_stack_bytes':16,'no_mmio':True,'no_spu':True,'registers_hi_lo_preserved':True,'installed':False,'runtime_tested':False}
Path(__file__).with_name('report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
