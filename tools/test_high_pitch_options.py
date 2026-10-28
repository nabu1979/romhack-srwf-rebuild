import importlib.util,unittest
AVAILABLE=all(importlib.util.find_spec(x) for x in ('numpy','scipy'))
@unittest.skipUnless(AVAILABLE,'optional existing diagnostic numpy/scipy unavailable')
class TestOptions(unittest.TestCase):
 def test_explicit_candidate(self):
  import numpy as np
  from diagnose_high_pitch_options import candidate
  x=np.array([0,100,200,100,0,-100,-200,-100]*8,dtype=float)
  for method in ('linear','polyphase'):
   r=candidate(x,3,4,method,20000)
   self.assertEqual(r['pitch_register'],15000)
   self.assertEqual(r['pitch_error_cents'],0)
   self.assertEqual(r['derived_frames'],48)
   self.assertEqual(r['extra_adpcm_bytes']%16,0)
 def test_reject_implicit_or_invalid_selection(self):
  import numpy as np
  from diagnose_high_pitch_options import candidate
  for u,d,m in ((1,1,'linear'),(0,1,'linear'),(9,10,'linear'),(3,4,'guessed')):
   with self.assertRaises(ValueError):candidate(np.zeros(56),u,d,m,20000)
if __name__=='__main__':unittest.main()
