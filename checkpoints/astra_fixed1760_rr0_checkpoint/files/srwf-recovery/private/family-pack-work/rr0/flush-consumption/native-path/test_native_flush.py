"""Authenticated F Flush instructions + explicit synthetic SPU oracle.
No original bytes, ROM, live RAM or rendered audio are written by this test.
Instruction counts are not cycle-accurate emulator measurements.
"""
from pathlib import Path
import hashlib, json, struct, sys, unittest
P=Path(__file__).resolve().parent
ROOT=P.parents[5]
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
KON=0x80150A80;KOF=0x80151188;MODE=0x8012D0A8;SPUBASE=0x8012CFDC
class Observed(native_flush.Native):
 def __init__(self):
  super().__init__();self.instructions=0;self.events=[];self.tap=[];self.trigger_tap=[];self.synthetic_callback=None
 def step(self):
  self.instructions+=1
  # Observe final a1 after the caller's OR delay slot, before original helper.
  if self.pc==0x800FE478:
   self.trigger_tap.append((self.r[4],self.r[5]&0xFFFFFF))
   if self.r[4]==1:self.tap.append(self.r[5]&0xFFFFFF)
  if self.synthetic_callback and self.pc==0x80002020:
   self.put(KON,0);self.pc=self.r[31];self.next_pc=self.pc+4;return
  super().step()
 def put(self,a,v,size=4):
  if hasattr(self,'events') and 0x1F801C00<=(a&0x1FFFFFFF)<0x1F801E00:
   self.events.append(dict(instruction=self.instructions,pc=self.pc,address=a&0x1FFFFFFF,size=size,value=v&((1<<(8*size))-1)))
  super().put(a,v,size)
 def fixture(self,mask,kof=0,mode=0,base=0x1F801C00):
  for b,n in [(0x80150A90,1296),(0x80150FC0,384),(0x80150FA0,24)]:
   for i in range(n):self.put(b+i,0,1)
  self.put(0x80151284,0,1);self.put(0x801512B8,1,1)
  self.put(MODE,mode);self.put(SPUBASE,base);self.put(KON,mask);self.put(KOF,kof)

def kon(events):return [e for e in events if e['address'] in (0x1F801D88,0x1F801D8A)]

class PendingSPU:
 """Pinned-source event ordering, not an emulator: sample every768 supplied ticks.
 ENDX read synchronizes; KON read does not. Every even sample consumes masks.
 """
 def __init__(self,phase=0):
  self.now=phase;self.generated=phase//768;self.pending=0;self.endx=0xFFFFFF;self.delays={};self.consumed=0
 def sync(self):
  for sample in range(self.generated+1,self.now//768+1):
   for v in tuple(self.delays):
    if self.delays[v]==4:self.endx&=~(1<<v)
    self.delays[v]-=1
    if not self.delays[v]:del self.delays[v]
   if sample%2==0 and self.pending:
    self.consumed|=self.pending
    for v in range(24):
     if self.pending>>v&1:self.delays[v]=4
    self.pending=0
  self.generated=self.now//768
 def write(self,half,value):
  self.sync();shift=half*16;self.pending=(self.pending&~(65535<<shift))|((value&65535)<<shift)
 def endx_read(self):self.sync();return self.endx
 def kon_read(self):return self.pending

class ForceVoice:
 """Relevant pinned SampleVoice/KeyOff ordering, supplied sample oracle only."""
 def __init__(self):self.phase='Attack';self.delay=4;self.env=0;self.has_samples=False;self.reads=0
 def keyoff(self):
  if self.phase not in('Off','Release'):self.phase='Release'
 def sample(self,irq9=False):
  if self.phase=='Off' and not irq9:return
  if not self.has_samples:
   if self.delay:
    self.delay-=1;return
   self.reads+=1;self.has_samples=True
  if self.phase=='Release' and self.env==0:self.phase='Off'

class NativeTests(unittest.TestCase):
 def test_all24_exact_emit(self):
  for v in range(24):
   m=Observed();mask=(1<<v)|(1<<((v+7)%24));m.fixture(mask);m.run()
   self.assertEqual(m.tap,[mask]);ks=kon(m.events)
   self.assertEqual([(e['pc'],e['value'])for e in ks],[(0x800FE550,mask&65535),(0x800FE558,mask>>16)])
   self.assertEqual(m.get(KON),0)
   self.assertTrue(all(e['address']not in(0x1F801D88,0x1F801D8A) for e in m.events[m.events.index(ks[-1])+1:]))
 def test_all24_exact_koff_emit(self):
  for v in range(24):
   bit=1<<v;m=Observed();m.fixture(0,bit);m.run()
   self.assertEqual(m.trigger_tap,[(0,bit),(1,0)])
   ks=[e for e in m.events if e['address']in(0x1F801D8C,0x1F801D8E)]
   self.assertEqual([(e['pc'],e['value'])for e in ks],[(0x800FE60C,bit&65535),(0x800FE610,bit>>16)])
   self.assertEqual(m.get(KOF),0)
 def test_force_koff_env0_is_not_immediate_bank_safe(self):
  v=ForceVoice();v.keyoff();self.assertEqual(v.env,0);self.assertEqual(v.phase,'Release')
  for _ in range(4):v.sample();self.assertEqual(v.env,0);self.assertEqual(v.phase,'Release')
  self.assertEqual(v.reads,0);v.sample();self.assertEqual(v.reads,1);self.assertEqual(v.phase,'Off')
  before=v.reads
  for _ in range(3):v.sample()
  self.assertEqual(v.reads,before)
  # Off+IRQ9 is a different domain: it can still read ADPCM.
  v.has_samples=False;v.sample(irq9=True);self.assertEqual(v.reads,before+1)
 def test_kof_and_callback_final_mask(self):
  m=Observed();m.fixture(1,1);m.run();self.assertEqual(m.tap,[0]);self.assertEqual(kon(m.events)[0]['value'],0)
  m=Observed();m.fixture(1);m.put(0x80150A90+30,1,2);m.put(0x80151140,0x80002020);m.synthetic_callback=True;m.run()
  self.assertEqual(m.tap,[0]);self.assertEqual(kon(m.events)[0]['value'],0)
 def test_deferred_or_aliased_not_qualified(self):
  m=Observed();m.fixture(1,mode=1);m.run();self.assertEqual(m.tap,[1]);self.assertEqual(kon(m.events),[])
  m=Observed();m.fixture(1,base=0x1F801C10);m.run();self.assertNotEqual(m.get(SPUBASE),0x1F801C00)
  self.assertFalse(any(e['pc']==0x800FE550 and e['address']==0x1F801D88 for e in m.events))
 def test_back_to_back_flush_minimal_fixture(self):
  m=Observed();m.fixture(1);self.assertEqual(m.run(),1602);m.run();ks=kon(m.events)
  self.assertEqual(ks[2]['instruction']-ks[0]['instruction'],1602)
  self.assertEqual(ks[3]['instruction']-ks[1]['instruction'],1602)
 def test_precise_bounded_witness_phases_all24(self):
  # Each oracle poll below explicitly advances one supplied master tick; this
  # verifies oracle event boundaries, not runtime poll-loop speed/WCET.
  for v in range(24):
   bit=1<<v
   for phase in range(1536):
    s=PendingSPU(phase);s.write(v//16,1<<(v%16));polls=0
    while polls<1536:
     s.now+=1;s.endx_read();polls+=1
     if not s.kon_read()&bit:break
    self.assertTrue(s.consumed&bit);self.assertLessEqual(polls,1536)
 def test_overwrite_defeats_naive_eight_sample_warmup(self):
  # Adversarial competing same-half writer, not claimed as supported F reachability.
  for v in range(24):
   for phase in range(1535):
    s=PendingSPU(phase);s.write(v//16,1<<(v%16));s.now+=1;s.write(v//16,0)
    s.now+=8*768;s.endx_read()
    self.assertFalse(s.consumed&(1<<v));self.assertTrue(s.endx&(1<<v))
 def test_stale_kon_read_not_consumption(self):
  s=PendingSPU();s.write(0,1);s.now=1536
  self.assertEqual(s.kon_read(),1);s.endx_read();self.assertEqual(s.kon_read(),0);self.assertEqual(s.consumed,1)

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(NativeTests)
 r=unittest.TextTestRunner(verbosity=2).run(suite)
 if not r.wasSuccessful():sys.exit(1)
 b=native_flush.EXE.read_bytes()
 report=dict(status='PASS_NATIVE_FLUSH_AND_SYNTHETIC_PENDING_ORACLE',source_sha256=hashlib.sha256(b).hexdigest(),groups=r.testsRun,voices=24,phases=1536,exact_emission_cases=24,exact_koff_cases=24,force_delay_bank_guards=True,pending_witness_cases=24*1536,adversarial_overwrite_cases=24*1535,flush_minimal_fixture_instructions=1602,hook_words={hex(a):hex(struct.unpack_from('<I',b,a-0x80010000+2048)[0])for a in(0x800FA9BC,0x800FA9C0,0x800FE088,0x800FE08C,0x800FE0A8,0x800FE0AC)},limits=['Explicit synthetic MMIO, CPU and SPU event model; not actual emulator execution','Same-half competing writer adversary is not asserted reachable in supported original F','1602 is one minimal fixture measurement, not a complete reachable CFG/WCET proof','No original bytes exported; report contains hashes, hook preimage words and bounded counters only','No GUI, installation, ROM upload, state/RAM export, pack or production adoption'])
 (P/'native-path-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
