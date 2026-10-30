"""Pure arithmetic tests, not PMON waveform/allocator/audio acceptance."""
import unittest
from pmon_feasibility import *

class PMONArithmeticTests(unittest.TestCase):
    def test_pinned_integer_boundary_and_clamp(self):
        self.assertEqual(pmon_pitch(4096, 0), 4096)
        self.assertEqual(pmon_pitch(4096, -32768), 0)
        self.assertEqual(pmon_pitch(4096, 32767), 8191)
        self.assertEqual(pmon_pitch(16383, 32767), 16383)
        self.assertEqual(pmon_pitch(4096, -99999), 0)
        self.assertEqual(pmon_pitch(4096, 99999), 8191)

    def test_inverse_interval_exhaustive_factor_boundaries(self):
        for base in (1, 2, 3, 100, 512, 4096, 8191, 8192, 16383):
            for factor in range(65536):
                target = pmon_pitch(base, factor - DEN)
                lo, hi = exact_factor_interval(base, target)
                self.assertLessEqual(lo, factor)
                self.assertLessEqual(factor, hi)
                if lo:
                    self.assertNotEqual(pmon_pitch(base, lo - 1 - DEN), target)
                if hi < 65535:
                    self.assertNotEqual(pmon_pitch(base, hi + 1 - DEN), target)

    def test_shared_factor_not_individual_feasibility(self):
        self.assertIsNotNone(exact_factor_interval(4096, 4096))
        self.assertIsNotNone(exact_factor_interval(4096, 4097))
        self.assertIsNone(shared_factor_interval([(4096, 4096), (4096, 4097)]))
        self.assertEqual(shared_factor_interval([(4096, 4096), (8192, 8192)]), (32768, 32771))

    def test_loop_arithmetic_not_waveform_proof(self):
        self.assertEqual(exact_loop_arithmetic(), dict(samples=1792, periods=7, blocks=64, bytes=1024))

    def test_invalid_input(self):
        for base in (0, 16384, True):
            with self.assertRaises(ValueError): pmon_pitch(base, 0)
        with self.assertRaises(ValueError): shared_factor_interval([])
        with self.assertRaises(ValueError): exact_loop_arithmetic(0)

if __name__ == '__main__': unittest.main()
