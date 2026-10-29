import unittest,struct
from effect_routing import inspect_exb,classify,mixer_after_host
from effects import prove_disabled_inputs
class EffectRouting(unittest.TestCase):
 def test_unread_bus_is_dry(self):
  d=bytearray(0x540);struct.pack_into('>H',d,0x142,0x8000|(33<<6));p=inspect_exb(d)
  self.assertFalse(classify(p,0,7)['proposed_eon']);self.assertTrue(classify(p,1,7)['proposed_eon'])
 def test_any_ira_read_prevents_elision_even_xsel_off(self):
  d=bytearray(0x540);struct.pack_into('>H',d,0x142,32<<6);p=inspect_exb(d)
  self.assertIsNone(classify(p,0,7)['proposed_eon'])
 def test_send0_is_dry_even_used_bus(self):
  d=bytearray(0x540);struct.pack_into('>H',d,0x142,36<<6);p=inspect_exb(d)
  self.assertFalse(classify(p,4,0)['proposed_eon']);self.assertIsNone(classify(p,4,1)['proposed_eon'])
 def test_host_override_prevents_false_muted_claim(self):
  table=[0]*18;r=mixer_after_host(table,[(i,0xe0)for i in range(5)])
  self.assertEqual(r[:6],[224,224,224,224,224,0]);self.assertEqual(table,[0]*18)
 def test_converter_proof_includes_full_selectors_and_hashes(self):
  d=bytearray(0x540);struct.pack_into('>H',d,0x142,36<<6);proof=prove_disabled_inputs(d)
  self.assertIn(0,proof);self.assertNotIn(4,proof);self.assertEqual(proof[0]['checked_instruction_count'],128);self.assertEqual(len(proof[0]['exb_sha256']),64)
 def test_bad_geometry_refuses(self):
  with self.assertRaises(ValueError):inspect_exb(bytes(1343))
 def test_mixer_pan_preserved_unless_explicitly_replaced(self):
  table=[0xef]*18;r=mixer_after_host(table,[(4,0xe0)])
  self.assertEqual(r[5],0xef);self.assertEqual(r[4],0xe0)
if __name__=='__main__':unittest.main()
