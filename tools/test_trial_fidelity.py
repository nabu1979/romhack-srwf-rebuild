import unittest
from audit_trial_fidelity import summary
from ss_reference_envelope import key_scale
class AuditTests(unittest.TestCase):
 def test_summary_absolute(self):
  self.assertEqual(summary([-2,0,1]),{'count':3,'mean_absolute':1,'maximum_absolute':2})
 def test_empty(self):self.assertEqual(summary([])['count'],0)
 def test_scale_negative_octave_clamped(self):
  self.assertEqual(key_scale(15<<11,0),0)
  self.assertEqual(key_scale(0,0),0)
  self.assertEqual(key_scale(1<<11,0),1)
if __name__=='__main__':unittest.main()
