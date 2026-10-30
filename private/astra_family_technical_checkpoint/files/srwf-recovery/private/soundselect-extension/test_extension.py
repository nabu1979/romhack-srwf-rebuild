import unittest
from pathlib import Path
from prepare_extension import *
EXE=Path(__file__).resolve().parent.parent/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.exe=EXE.read_bytes()
 def test_preserves_and_appends(self):
  t=inspect(self.exe); self.assertEqual(len(t),122)
  self.assertEqual(t[:106],self.exe[offset(0x8012ca74):offset(0x8012ca74)+106])
  self.assertEqual(t[106:-2:2],bytes(EXTRA_CUES));self.assertEqual(t[107:-2:2],bytes(range(240,247)))
  self.assertEqual(t[-2:],b'\xff\xff')
 def test_address_relocation_sign_carry(self):
  for addr in [0x80200100,0x80208000,0x8030fffc]:
   p=patch_plan(self.exe,addr,0x80200020);self.assertEqual(len(p),7)
   for k,expected in [(0,addr+1),(2,addr),(4,addr)]:
    hi=p[k][2]&65535;lo=p[k+1][2]&65535
    if lo&32768:lo-=65536
    self.assertEqual((hi<<16)+lo,expected)
 def test_wrong_original_fails_closed(self):
  with self.assertRaises(ValueError):inspect(self.exe[:-1])
 def test_resident_boundary(self):
  with self.assertRaises(ValueError):patch_plan(self.exe,0x8012ca74,0x80200020)
 def test_labels_and_delegation(self):
  c=generate_c(self.exe);self.assertIn('0x8006805c',c)
  for i in EXTRA_ARCHIVES:self.assertIn(','.join(map(str,f'{i:03}'.encode()+b'\xff')),c)
if __name__=='__main__':unittest.main()
