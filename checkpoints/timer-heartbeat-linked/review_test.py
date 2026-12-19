"""Independent additional ABI/fault checks; native/BIOS remain stubs."""
import contextlib,io,json
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
 from test_link import *

class Clobber(Probe):
 def step(self):
  pc=self.pc
  super().step()
  if pc in (ENTER,EXIT,REGISTRAR):
   # Legal caller-saved ABI clobbers beyond the original test's minimal stubs.
   for n in (1,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25):self.r[n]=(0xace00000+n)&0xffffffff
   self.hi=0xabcd;self.lo=0xdcba

cases=0
for seed in range(8):
 r=regs(seed);m=Clobber(a.labels['start_wrapper'],r);m.run({r[31]})
 expect=r[:]
 for n in [2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25]:expect[n]=0x12340000+n
 assert m.r==expect and (m.hi,m.lo)==(0x12345678,0x87654321)
 assert m.get(STATE)==1 and m.get(CALLBACK)==a.labels['heartbeat']
 # IRQ callback after terminal stop must not increment.
 m.pc,m.next_pc=a.labels['stop'],a.labels['stop']+4;m.r[31]=r[31]
 m.run({r[31]});assert m.get(STATE)==0 and m.get(STATE+20)==2
 ticks=m.get(STATE+16)
 m.pc,m.next_pc=a.labels['heartbeat'],a.labels['heartbeat']+4;m.r[31]=r[31]
 m.run({r[31]});assert m.get(STATE+16)==ticks
 cases+=1

# A failed registration must leave original timer state unchanged.
r=regs();m=Probe(a.labels['start_wrapper'],r);m.reject_register=True
m.put(TIMER+8,1234);m.put(TIMER,99);m.run({r[31]})
assert m.get(TIMER+8)==1234 and m.get(TIMER)==99 and m.get(TIMER+4)==0x200
report={'abi_clobber_and_late_callback_cases':cases,'status':'PASS','registration_failure_original_timer_preserved':True,'runtime_tested':False}
Path(__file__).with_name('review-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

class Ack(Clobber):
 def step(self):
  old=self.get(ISTAT);start=len(self.writes)
  super().step()
  if any(addr==ISTAT for addr,_,_ in self.writes[start:]):
   # Hardware I_STAT write-zero-to-clear, preserving foreign pending bits.
   value=self.get(ISTAT)&0xffff
   self.put(ISTAT,old&value)

pending_cases=0
for foreign in range(2048):
 if foreign&64:continue
 r=regs();m=Ack(a.labels['start_wrapper'],r);m.put(ISTAT,foreign);m.put(IMASK,foreign);m.put(SOFTMASK,foreign)
 m.run({r[31]});assert m.get(ISTAT)==foreign and m.get(IMASK)==foreign|64
 m.put(ISTAT,foreign|64)
 m.pc,m.next_pc=a.labels['stop'],a.labels['stop']+4;m.r[31]=r[31]
 m.run({r[31]})
 assert m.get(ISTAT)==foreign and m.get(IMASK)==foreign and m.get(SOFTMASK)==foreign
 pending_cases+=1
report['foreign_pending_mask_cases']=pending_cases
Path(__file__).with_name('review-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
