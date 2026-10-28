import math,unittest
from fractions import Fraction
from spu_loop_resample import *
class LoopResampleTests(unittest.TestCase):
 def test_alignment(self):
  p=plan_loop(100,13,50,10000);self.assertEqual(p['resampled_loop_frames'],28);self.assertEqual(p['resampled_loop_start']%28,0);self.assertEqual(p['total_frames']%28,0)
 def test_exact_source_phase(self):
  for period in [1,2,13,27,28,29,37,57,1963]:
   p=plan_loop(period+30,11,11+period,100000)
   for t in range(p['resampled_loop_start'],p['total_frames']):self.assertEqual(source_position(p,t),source_position(p,t+p['resampled_loop_frames']))
 def test_no_onset_padding(self):
  p=plan_loop(100,13,50,1000);x=resample_loop(list(range(100)),p);self.assertEqual(x[0],0);self.assertEqual(p['leading_silence_frames'],0)
 def test_period_compensation(self):
  p=plan_loop(1000,30,967,10000);r=p['pitch_compensation_ratio']
  self.assertAlmostEqual(p['resampled_loop_frames']/(44100*r),p['original_period_frames']/44100)
  q=corrected_pitch(p,60,60);self.assertAlmostEqual(q['quantized_period_seconds']/q['original_period_seconds'],2**(-q['error_cents']/1200))
 def test_identity(self):
  pcm=list(range(100));p=plan_loop(100,28,84,1000);self.assertEqual(resample_loop(pcm,p),pcm[:84]);self.assertEqual(corrected_pitch(p,60,60)['error_cents'],0)
 def test_pitch_range(self):
  p=plan_loop(100,28,84,1000)
  for key in [-1000,1000]:
   with self.assertRaises(ValueError):corrected_pitch(p,key,120)
 def test_budget(self):
  with self.assertRaises(ValueError):plan_loop(100,13,50,1)
 def test_wrap_interpolation(self):
  p=plan_loop(3,0,3,100);x=resample_loop([0,100,200],p);self.assertTrue(all(0<=v<=200 for v in x));self.assertEqual(len(x),28)
if __name__=='__main__':unittest.main(verbosity=2)
