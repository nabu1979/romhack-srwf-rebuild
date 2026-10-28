import unittest
import numpy as np
from ss_adpcm_audition import interpolate_forward,bend_pitch_register
class LoopInterpolationTests(unittest.TestCase):
 def test_bend_instrument_ranges(self):
  self.assertEqual(bend_pitch_register(4096,0,12),2048)
  self.assertEqual(bend_pitch_register(4096,0,0),4096)
  self.assertEqual(bend_pitch_register(4096,0,13),1024)
 def test_fractional_end_uses_loop_start(self):
  np.testing.assert_allclose(interpolate_forward(np.array([1.,2.,3.,4.]),np.array([3.,3.5,3.75]),1),[4,3,2.5])
 def test_wrapped_period(self):
  np.testing.assert_allclose(interpolate_forward(np.array([1.,2.,3.,4.]),np.array([4.,4.5,7.,7.5]),1),[2,2.5,2,2.5])
 def test_before_loop_unchanged(self):
  np.testing.assert_allclose(interpolate_forward(np.array([1.,2.,3.,4.]),np.array([0.,.5,1.5]),1),[1,1.5,2.5])
 def test_no_loop_still_silence_outside(self):
  np.testing.assert_allclose(interpolate_forward(np.array([1.,2.]),np.array([0.,1.,2.])),[1,2,0])
 def test_invalid_loop(self):
  with self.assertRaises(ValueError):interpolate_forward(np.array([1.,2.]),np.array([1.]),2)
if __name__=='__main__':unittest.main()
