import unittest
from lfo_usage import analyze

def plan(notes,controls=()):
 return dict(notes=notes,controls_and_flow=list(controls),regions=[{},{}])
def note(region=0,ch=0):return dict(region_id=region,channel=ch)
def cc(value,ch=0,order=1):return dict(type='controller',controller=1,value=value,channel=ch,event_order=order)
class Usage(unittest.TestCase):
 def test_no_cc1(self):
  p=dict(first=plan([note()]),loop=None)
  a=analyze(p,0,0x66c0,True)
  self.assertTrue(a['depths_proven_always_off']);self.assertEqual(a['effective_hardware_word'],0x6600)
 def test_low_half_does_not_enable(self):
  p=dict(first=plan([note()],[cc(0),cc(63)]),loop=None)
  self.assertTrue(analyze(p,0,0x5296,True)['depths_proven_always_off'])
 def test_on_other_channel_is_safe(self):
  p=dict(first=plan([note()],[cc(127,1)]),loop=None)
  self.assertTrue(analyze(p,0,0x5296,True)['depths_proven_always_off'])
 def test_later_on_blocks_even_after_gate_release(self):
  p=dict(first=plan([note()],[cc(64,0,999999)]),loop=None)
  a=analyze(p,0,0x5296,True)
  self.assertFalse(a['depths_proven_always_off']);self.assertEqual(a['effective_hardware_word'],0x5296)
 def test_steady_other_channel_note_carries_witness(self):
  p=dict(first=plan([note()],[cc(64,1)]),loop=plan([note(ch=1)]))
  self.assertFalse(analyze(p,0,0x5296,True)['depths_proven_always_off'])
 def test_ungated_never_elided(self):
  p=dict(first=plan([note()]),loop=None)
  self.assertFalse(analyze(p,0,0x5296,False)['depths_proven_always_off'])
 def test_unused_kept_for_separate_reachability_policy(self):
  p=dict(first=plan([note(region=1)]),loop=None)
  a=analyze(p,0,0x5296,True)
  self.assertEqual(a['used_layer_notes'],0);self.assertFalse(a['depths_proven_always_off'])
 def test_no_depth_stays_equal(self):
  p=dict(first=plan([note()]),loop=None)
  a=analyze(p,0,0x5200,True)
  self.assertEqual(a['effective_hardware_word'],0x5200);self.assertEqual(a['treatment'],'unchanged')
if __name__=='__main__':unittest.main()
