import unittest
import numpy as np
from ss_reference_envelope import key_scale,attenuation_gain,curve,pan_gains,worst_release_frames,advance
class Envelope(unittest.TestCase):
 def env(self,**kw):
  d=dict(attack=16,hold=False,decay1=0,decay2=6,release=18,decay_level=0,key_rate_scale=0,loop_start_link=False);d.update(kw);return d
 def test_initial(self):
  levels,gain=curve(self.env(),0x7000,4,4);self.assertEqual(levels[0],640);self.assertEqual(gain[0],127/131072)
 def test_keyscale(self):
  self.assertEqual(key_scale(0x7000,0),0);self.assertEqual(key_scale(0x7000,4),2);self.assertEqual(key_scale(0x3800,14),15);self.assertEqual(key_scale(0x3800,15),0)
 def test_instant(self):
  levels,_=curve(self.env(attack=31),0x0800,4,4);self.assertEqual(levels[0],0)
 def test_release(self):
  levels,_=curve(self.env(attack=31,decay2=0),0x0800,22000,100);self.assertGreater(levels[-1],640);self.assertTrue(np.all(np.diff(levels[100:].astype(int))>=0))
 def test_combined_tl(self):
  _,g=curve(self.env(),0,1,1,total_level=42);self.assertEqual(g[0],attenuation_gain(808))
 def test_pan(self):
  self.assertEqual(pan_gains(5),(.1875,1));self.assertEqual(pan_gains(21),(1,.1875));self.assertEqual(pan_gains(15),(0,1))
 def test_release_bound(self):
  for rate in [10,11,12,13,18,31]:
   frames=worst_release_frames(0x68c1,0,rate)
   level=0
   for sample in range(frames):level=advance(level,rate,0,False,sample+37)
   self.assertEqual(level,1023)
  self.assertIsNone(worst_release_frames(0,0,0))
 def test_refusal(self):
  with self.assertRaises(ValueError):curve(self.env(decay1=1),0,10,10)
if __name__=='__main__':unittest.main()
