import unittest
import numpy as np
from compare_audio import compare,FS
class Compare(unittest.TestCase):
 def test_fixed_shift_and_gain(self):
  t=np.arange(8*FS)/FS;x=np.zeros((len(t),2))
  for a,b,f in [(0,.7,220),(1,1.8,329.63),(2.3,3,293.66),(3.4,4.7,440),(5.1,6,261.63),(6.4,7.8,392)]:
   m=(t>=a)&(t<b);env=np.sin(np.pi*(t[m]-a)/(b-a))**2
   x[m,0]=.2*env*np.sin(2*np.pi*f*t[m]);x[m,1]=.1*env*np.sin(2*np.pi*f*t[m]+.3)
  y=np.vstack((np.zeros((round(1.2*FS),2)),.5*x,np.zeros((FS,2))))
  r=compare(x,y);self.assertAlmostEqual(r['capture_start_seconds'],1.2,places=2);self.assertGreater(r['shift_only_log_envelope_correlation'],.99);self.assertGreater(r['shift_only_chroma_cosine'],.99)
 def test_silent_reference_rejected(self):
  with self.assertRaises(ValueError):compare(np.zeros((8*FS,2)),np.zeros((9*FS,2)))
 def test_short_capture_rejected(self):
  t=np.arange(8*FS)/FS;x=np.sin(t*440*2*np.pi)[:,None]*np.ones((1,2))
  with self.assertRaises(ValueError):compare(x,x[:FS])
if __name__=='__main__':unittest.main(verbosity=2)
