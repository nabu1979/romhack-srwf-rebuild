"""Synthetic boundary tests; no copyrighted input fixture."""
import unittest
from audit_ss_catalog_readiness import audit
from spu_loop_resample import plan_loop,corrected_pitch
class Census(unittest.TestCase):
 def test_wrong_revision_rejected(self):
  with self.assertRaises(ValueError):audit(b'not an original')
 def test_loop_plan_natural_bounds(self):
  p=plan_loop(1000,100,1000,512*1024);self.assertEqual(p['adpcm_bytes']%16,0)
  with self.assertRaises(ValueError):plan_loop(100,100,100,512*1024)
 def test_pitch_out_of_range_is_not_clamped(self):
  p={'ratio_numerator':1,'ratio_denominator':1,'original_period_frames':100,'resampled_loop_frames':100}
  with self.assertRaises(ValueError):corrected_pitch(p,127,0)
if __name__=='__main__':unittest.main()
