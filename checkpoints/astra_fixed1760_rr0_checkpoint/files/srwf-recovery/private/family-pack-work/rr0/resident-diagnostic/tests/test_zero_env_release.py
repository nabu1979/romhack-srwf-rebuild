"""Relevant pinned SPU transition oracle, not an emulator or audio decoder.
Supports the foreign-bank proof only AFTER an exact nonoverridden KOFF witness.
"""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
SPU=P.parents[1]/'private-official-source/spu.cpp'
class Voice:
 def __init__(self,phase='Attack',delay=4,has_samples=False,irq9=False):
  self.phase=phase;self.delay=delay;self.has_samples=has_samples;self.irq9=irq9
  self.env=0;self.counter_increment=0;self.reads=0;self.position=0
 def keyoff(self):
  if self.phase not in('Off','Release'):self.phase='Release'
 def keyon(self):
  self.phase='Attack';self.delay=4;self.has_samples=False;self.env=0;self.position=0
 def sample(self):
  if self.phase=='Off'and not self.irq9:return
  if not self.has_samples:
   if self.delay:self.delay-=1;return
   self.reads+=1;self.has_samples=True;self.position=0
  # Counter_increment can be zero (all-bits-set release rate). The reached
  # target check is OUTSIDE the conditional envelope Tick in pinned TickADSR.
  if self.phase=='Release'and self.env<=0:self.phase='Off'
  self.position+=4
  if self.position>=28:self.position-=28;self.has_samples=False

def main():
 cases=0
 for phase in('Off','Attack','Decay','Sustain','Release'):
  for delay in range(5):
   for has_samples in(False,True):
    for increment in(0,1,0x8000):
     v=Voice(phase,delay,has_samples);v.counter_increment=increment;v.keyoff()
     for _ in range(8):v.sample()
     assert v.env==0 and v.phase=='Off'
     reads=v.reads
     for _ in range(100):v.sample()
     assert v.reads==reads;cases+=1
 # Actual pending-mask consumer orders KeyOff before KeyOn. An old pending KON
 # consumed together with KOFF restarts Attack; zero ENVX then proves nothing.
 v=Voice();v.keyoff();v.keyon()
 for _ in range(8):v.sample()
 assert v.env==0 and v.phase=='Attack';reads=v.reads
 for _ in range(100):v.sample()
 assert v.reads>reads
 # Off is not a no-fetch certificate in IRQ9-enabled mode.
 v=Voice('Off',0,False,True);v.sample();assert v.reads==1
 data=SPU.read_bytes();assert b'if (adsr_envelope.counter_increment > 0)'in data and b'if (adsr_phase != ADSRPhase::Sustain)'in data
 report=dict(status='PASS_SCOPED_ZERO_ENV_RELEASE_TRANSITION_ORACLE',zero_envelope_release_cases=cases,infinite_release_counter_zero_included=True,old_pending_KON_override_counterexample=True,IRQ9_off_required=True,pinned_spu_sha256=hashlib.sha256(data).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),source_facts=['spu.cpp KeyOff1753ff setsRelease unlessalreadyOff/Release','TickADSR1970ff checksReleaseENVXtargetoutsidecounterTickcondition','SampleVoice2173ff handlesfourkeyondelaysamplesbeforefirstADPCMfetch','SPUpendingconsumer2710ff appliesKOFFthenKON'],required_guards=['ExactKOFFconsumptionwithoutsame-sampleorinterveningKON','Stablephysicalvoiceepochandbank/allocationgeneration','Atleast8qualifiedelapsedSPUsamples','SynchronizedENVX0andnoownnative/HWpendingKON','IRQ9offcontinuity'],limits=['Relevant transition oracle only; not compiled completeSPU/core or audio/cycle execution','DoesnotmintKOFFwitnessorsoftwarewriter/clockqualification','No claim that ENVX0 alone, recordpitch0 or nativeClose alone is bank-safe'])
 (P/'zero-env-release-results.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],cases)
if __name__=='__main__':main()
