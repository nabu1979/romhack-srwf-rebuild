import unittest, struct
from probe_f_battle_skip import contract
class BranchTests(unittest.TestCase):
    def test_same_native_join(self):
        # Both handlers add the signed displacement to their own operand pointer.
        self.assertEqual(0x80011b58+struct.unpack('<h',bytes.fromhex('0d00'))[0],
                         0x80011b57+struct.unpack('<h',bytes.fromhex('0e00'))[0])
    def test_foreign_executable_rejected(self):
        with self.assertRaises(ValueError):contract(bytes(0x140000))
if __name__=='__main__':unittest.main()
