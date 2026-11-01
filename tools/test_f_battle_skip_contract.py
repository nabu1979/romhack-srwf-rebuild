import unittest, struct
from probe_f_battle_skip import contract
from build_f_skip_input_probe import verify_fixed_gp
class BranchTests(unittest.TestCase):
    def test_same_native_join(self):
        # Both handlers add the signed displacement to their own operand pointer.
        self.assertEqual(0x80011b58+struct.unpack('<h',bytes.fromhex('0d00'))[0],
                         0x80011b57+struct.unpack('<h',bytes.fromhex('0e00'))[0])
    def test_original_gp_cannot_be_allocated(self):
        # Actual failure: addiu gp,zero,0x37 followed by sh gp,(t0).
        for word in (0x241c0037,0xa51c0000):
            with self.assertRaises(ValueError):verify_fixed_gp(struct.pack('<I',word))
        verify_fixed_gp(struct.pack('<II',0x24080037,0xa5080000))
    def test_foreign_executable_rejected(self):
        with self.assertRaises(ValueError):contract(bytes(0x140000))
if __name__=='__main__':unittest.main()
