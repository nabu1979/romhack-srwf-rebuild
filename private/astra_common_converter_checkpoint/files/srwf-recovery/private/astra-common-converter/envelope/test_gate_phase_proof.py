"""Asset-free lower-bound and service-contract regressions."""
from pathlib import Path
import random,sys,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path[:0]=[str(ROOT/'srwf-code-recovery/tools'),str(P)]
from gate_phase_proof import earliest_d1_exit_frames,gate_contract
from common_envelope import source_transitions
from ss_reference_envelope import advance

class Tests(unittest.TestCase):
 def test_all_constant_source_fields(self):
  # Compare bound against exact fast transitions at every raw/DL field; a
  # conservative union bound also applies when any constant member is chosen.
  for raw in range(1,32):
   for dl in range(1,32):
    for scales in ((0,),(15,),(0,1,7,15)):
     b=earliest_d1_exit_frames(raw,dl,scales)['lower_bound_frames']
     for scale in scales:
      for phase in (0,37):
       t=source_transitions(31,raw,0,1,dl,scale,phase)
       self.assertLessEqual(b,t['decay1_duration_frames'])
 def test_arbitrary_scale_switch(self):
  rng=random.Random(0xD1)
  for _ in range(160):
   raw=rng.randrange(1,32);dl=rng.randrange(1,32)
   scales=sorted(set(rng.randrange(16)for _ in range(4)))
   bound=earliest_d1_exit_frames(raw,dl,scales)['lower_bound_frames']
   offset=rng.randrange(65536);level=0
   for i in range(1,min(bound+4,20000)):
    before=level;level=advance(level,raw,rng.choice(scales),False,offset+i)
    if before>>5==dl:
     self.assertGreaterEqual(i,bound);break
 def test_contract(self):
  b=earliest_d1_exit_frames(1,12,[0])
  self.assertEqual(b['lower_bound_frames'],1568770)
  c=gate_contract(3938,585,294402,1470)
  self.assertEqual(c['max_gate_source_services'],1724)
  self.assertGreater(c['maximum_service_interval_samples_exclusive'],88)
  self.assertIsNone(earliest_d1_exit_frames(0,1,[0])['lower_bound_frames'])
  self.assertEqual(earliest_d1_exit_frames(1,0,[0])['lower_bound_frames'],1)

if __name__=='__main__':unittest.main(verbosity=2)
