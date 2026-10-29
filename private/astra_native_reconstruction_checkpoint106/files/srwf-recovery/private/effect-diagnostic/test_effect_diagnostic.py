import struct,unittest
from effect_diagnostic import select_route,POLICIES,inspect_exb
if not __debug__:raise RuntimeError('Assertions required')
def dsp(*buses):
 b=bytearray(0x540)
 for step,bus in enumerate(buses):struct.pack_into('>H',b,0x140+step*8+2,(32+bus)<<6)
 return inspect_exb(bytes(b))
class Routes(unittest.TestCase):
 def test_live4_eon_is_explicit(self):
  r=select_route(dsp(1,4),4,4,POLICIES[0]);self.assertIs(r['proposed_eon'],True);self.assertEqual(r['status'],POLICIES[0]);self.assertEqual(len(r['lost_semantics']),3)
 def test_live4_dry_is_explicit(self):self.assertIs(select_route(dsp(1,4),4,4,POLICIES[1])['proposed_eon'],False)
 def test_bus1_both_legacy_unchanged(self):
  for p in POLICIES:self.assertEqual(select_route(dsp(1,4),1,2,p)['status'],'legacy_bus1_binary_eon_approximation')
 def test_unread_bus4_never_wet(self):
  for p in POLICIES:self.assertEqual(select_route(dsp(1),4,7,p)['status'],'source_bus_unread_dry')
 def test_unread_bus0_never_wet(self):
  for p in POLICIES:self.assertIs(select_route(dsp(1,4),0,7,p)['proposed_eon'],False)
 def test_bus2_live_remains_refused(self):
  for p in POLICIES:
   with self.assertRaisesRegex(ValueError,'bus remains refused: 2'):select_route(dsp(1,2,4),2,1,p)
 def test_bus2_no_source_send_accepted(self):self.assertEqual(select_route(dsp(2),2,0,POLICIES[0])['status'],'no_source_send')
 def test_other_live_refused(self):
  with self.assertRaises(ValueError):select_route(dsp(15),15,7,POLICIES[0])
 def test_unknown_policy_refused(self):
  with self.assertRaises(ValueError):select_route(dsp(4),4,4,'automatic')
 def test_bad_shape_and_values_refused(self):
  with self.assertRaises(ValueError):inspect_exb(bytes(100))
  for b,l in [(16,4),(4,8),(-1,0),(True,1),(4,False),(4,1.0)]:
   with self.assertRaises(ValueError):select_route(dsp(4),b,l,POLICIES[0])
if __name__=='__main__':unittest.main(verbosity=2)
