import sys,struct,json,hashlib,random
from pathlib import Path
from link_codegen import *
from test_psf_resident_loader import Machine,words
ORIGINAL=ROOT/'srwf-recovery/private/v006/files/SLPS_017.27'
orig=ORIGINAL.read_bytes();assert hashlib.sha256(orig).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
sites={'alternate_guard':0x800FA7E8,'sound_stop_guard':0x800F7698,'reset_all_guard':0x8006A234,'shutdown_guard':0x800674B8,'registrar_guard':0x80102F68,'config_guard':0x8010F73C,'reset_guard':0x8010F874}
hooks={name:dict(pc=pc,words=struct.unpack_from('<II',orig,pc-0x80010000+2048))for name,pc in sites.items()}
blob,a=generate(hooks);code=words(blob,BASE)
class Probe(Machine):
 def __init__(self,entry,registers):
  super().__init__(code,entry,registers);self.irq=True;self.native=0;self.calls=[];self.reject_register=False;self.mmio=[]
  for q in range(registers[29]-1024,registers[29]+64,4):self.put(q,0)
  for q in range(STATE,STATE+64,4):self.put(q,0)
  for addr,value in [(INIT,1),(0x8012D54C,1),(CALLBACK,0),(SOFTMASK,5),(IMASK,5),(ISTAT,5),(0x8012EB64,0x8012EB44),(0x8012EB4C,0x80102F68),(0x8012EB68,ISTAT),(0x8012EB6C,IMASK),(TIMER,0),(TIMER+4,0x200),(TIMER+8,0)]:self.put(addr,value)
 def step(self):
  if self.pc in (ENTER,EXIT,REGISTRAR,0x800FA8B8):
   pc=self.pc;ret=self.r[31];self.calls.append(pc)
   if pc==ENTER:self.r[2]=int(self.irq);self.irq=False
   elif pc==EXIT:self.irq=True
   elif pc==0x800FA8B8:
    self.native+=1
    for n in [2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25]:self.r[n]=0x12340000+n
    self.hi=0x12345678;self.lo=0x87654321
   else:
    assert not self.irq and self.r[4]==6 and self.get(STATE+24)==1
    old=self.get(CALLBACK);new=self.r[5];self.r[2]=old
    if not self.reject_register:
     self.put(CALLBACK,new);self.put(IMASK,(self.get(IMASK)&~64)|(64 if new else 0));self.put(SOFTMASK,(self.get(SOFTMASK)&~64)|(64 if new else 0))
   self.pc,self.next_pc=ret,ret+4;return
  w=self.code[self.pc];fn=w&63
  if w>>26==0 and fn in (17,19):
   assert self.pending_load is None
   if fn==17:self.hi=self.r[(w>>21)&31]
   else:self.lo=self.r[(w>>21)&31]
   self.executed.append(self.pc);self.pc,self.next_pc=self.next_pc,self.next_pc+4;return
  if w>>26 in (35,37) and self.r[(w>>21)&31]+((w&65535)-65536 if w&32768 else w&65535)==TIMER+4:raise AssertionError('MODE read')
  before=len(self.writes);oldistat=self.get(ISTAT);super().step()
  for row in self.writes[before:]:
   if 0x1f800000<=row[0]<0x20000000:self.mmio.append(row)
   if row[0]==ISTAT:self.put(ISTAT,oldistat & row[2])
 def run(self,ends):
  for _ in range(4000):
   if self.pc in ends:return
   self.step()
  raise AssertionError('not bounded')

def regs(seed=0):
 r=[random.Random(seed+i).getrandbits(32)for i in range(32)];r[0]=0;r[29]=0x801fff80-(4 if seed%2 else 0);r[31]=0x80053fec;return r
cases=0;worst=0
# Native-first wrapper: nominal and independently enumerated rejected guards.
for failure in ['none','critical','attempted','init','vblank','callback','softmask','mask','pending','table','registerfail']:
 for seed in range(4):
  r=regs(seed);m=Probe(a.labels['start_wrapper'],r)
  if failure=='critical':m.irq=False
  alter={'attempted':(STATE+20,2),'init':(INIT,0),'vblank':(0x8012D54C,0),'callback':(CALLBACK,0x80022220),'softmask':(SOFTMASK,0x45),'mask':(IMASK,0x45),'pending':(ISTAT,0x40),'table':(0x8012EB64,0x80000000)}
  if failure in alter:m.put(*alter[failure])
  if failure=='registerfail':m.reject_register=True
  before={x:m.get(x) for x in [CALLBACK,SOFTMASK,IMASK,ISTAT,TIMER,TIMER+4,TIMER+8]}
  m.hi=111;m.lo=222;m.writes.clear();m.run({r[31]})
  expected=r[:]
  for n in [2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25]:expected[n]=0x12340000+n
  assert m.r==expected,(failure,[(i,hex(v),hex(expected[i]))for i,v in enumerate(m.r)if v!=expected[i]])
  assert(m.hi,m.lo)==(0x12345678,0x87654321)and m.native==1 and not m.load_hazards
  if failure=='none':assert m.get(STATE)==1 and m.get(CALLBACK)==a.labels['heartbeat'] and m.get(TIMER+4)==0x258
  elif failure!='registerfail':
   assert not m.mmio,(failure,m.mmio)
   assert before=={x:m.get(x)for x in before}
  else:
   assert m.get(STATE)==0 and m.get(CALLBACK)==0 and m.get(IMASK)==5
   assert not m.mmio and before=={x:m.get(x)for x in before}
  assert m.get(ISTAT)==before[ISTAT],(failure,'foreign pending changed')
  assert m.irq==(failure!='critical');cases+=1;worst=max(worst,len(m.executed))
# Each guard both target/non-target, own/internal bypass, and native displaced effects.
for name,h in hooks.items():
 for targeted in [False,True]:
  for internal in [0,1]:
   for masked in [False,True]:
    r=regs();r[4]=6 if name=='registrar_guard' and targeted else (0xf2000002 if targeted else 1)
    r[2]=0 if targeted else 1
    m=Probe(a.labels[name],r);m.irq=not masked;m.hi=123;m.lo=456
    for off,value in [(0,1),(4,1),(8,1),(20,1),(24,internal),(28,1)]:m.put(STATE+off,value)
    m.put(TIMER+4,0x258);m.put(CALLBACK,a.labels['heartbeat']);m.put(IMASK,0x45);m.put(SOFTMASK,0x45);m.writes.clear()
    pc=h['pc'];w0,w1=h['words'];ends={pc+8}
    if w0>>26 in(4,5):ends.add(pc+4+(((w0&65535)-65536)if w0&32768 else(w0&65535))*4)
    baseline=Machine({pc:w0,pc+4:w1},pc,r)
    for q in range(r[29]-64,r[29]+64,4):baseline.put(q,0)
    baseline.hi=123;baseline.lo=456;baseline.step();baseline.step()
    m.run(ends)
    assert m.r==baseline.r and m.pc==baseline.pc,(name,targeted,internal,masked)
    assert(m.hi,m.lo)==(123,456)and not m.load_hazards
    shouldstop=not internal and (targeted or name in ('sound_stop_guard','reset_all_guard','shutdown_guard'))
    if shouldstop:assert m.get(STATE)==0 and m.get(STATE+20)==2 and m.get(CALLBACK)==0 and m.get(IMASK)==5 and m.get(TIMER+4)==0x200
    else:assert m.get(STATE)==1 and m.get(CALLBACK)==a.labels['heartbeat'] and not m.mmio
    assert m.get(ISTAT)==5,'foreign pending changed'
    assert m.irq==(not masked)
    cases+=1;worst=max(worst,len(m.executed))
report=dict(cases=cases,code_bytes=len(blob),max_instructions=worst,base=hex(BASE),state=hex(STATE),end=hex(END),native_and_bios_calls='stubbed; original hook replay executed',runtime_tested=False,irq_enabled=False)
Path(__file__).with_name('linked-test-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
