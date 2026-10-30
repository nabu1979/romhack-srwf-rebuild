import unittest
from fractions import Fraction
from cadence_probe import (square_hold_report, fixed_wave_frequency,
                           phrase_bank_estimate)


class CadenceTest(unittest.TestCase):
    def test_record14_declared_cadence(self):
        r = square_hold_report(31, 735)
        self.assertEqual(r['source_counter_period_samples'], 1)
        self.assertEqual(r['source_square_half_period_samples'], 128)
        self.assertEqual(r['joint_period_samples'], 188160)
        self.assertEqual(r['source_edges_in_period'], 1470)
        self.assertEqual(r['held_edges_in_period'], 66)
        self.assertEqual(r['mismatched_sign_samples'], 97182)
        self.assertEqual(r['ideal_sampled_fundamental_alias_hz']['decimal'],
                         7.734375)
        self.assertFalse(r['exact_square_sign'])
        self.assertFalse(r['physical_timing_measured'])

    def test_exact_edge_aligned_hold(self):
        self.assertTrue(square_hold_report(31, 128)['exact_square_sign'])
        self.assertTrue(square_hold_report(31, 64)['exact_square_sign'])

    def test_same_rate_wrong_phase_not_exact(self):
        self.assertFalse(square_hold_report(31, 128, initial_phase=1)
                         ['exact_square_sign'])

    def test_sample_cadence_all_phases(self):
        for phase in range(256):
            self.assertTrue(square_hold_report(31, 1, initial_phase=phase)
                            ['exact_square_sign'])

    def test_faster_is_not_itself_exact(self):
        # About501Hz does not align the128-sample source edges either.
        self.assertFalse(square_hold_report(31, 88)['exact_square_sign'])

    def test_phase_does_not_remove60hz_limit(self):
        for phase in (1, 63, 127, 128, 255):
            r = square_hold_report(31, 735, initial_phase=phase)
            self.assertFalse(r['exact_square_sign'])
            self.assertEqual(r['source_edges_in_period'], 1470)
            self.assertEqual(r['held_edges_in_period'], 66)

    def test_baked_wave_bend_scales_lfo(self):
        f = Fraction(44100, 256)
        self.assertEqual(fixed_wave_frequency(f, Fraction(1, 2)), f / 2)
        self.assertEqual(fixed_wave_frequency(f, Fraction(2)), f * 2)

    def test_phrase_estimate_distinguishes_limit(self):
        r = phrase_bank_estimate([28, 29], phases=256, existing_sample_bytes=16)
        self.assertEqual(r['one_phase_gate_only_bytes'], 80)
        self.assertEqual(r['total_gate_only_bytes'], 20496)
        self.assertTrue(r['not_storage_lower_bound'])
        self.assertFalse(r['release_audio_included'])

    def test_bad_inputs(self):
        for f, c in ((32, 735), (-1, 735), (31, 0), (True, 735)):
            with self.assertRaises(ValueError): square_hold_report(f, c)
        with self.assertRaises(ValueError):
            square_hold_report(0, 997, max_cycle_samples=1000)
        with self.assertRaises(ValueError):
            square_hold_report(31, 735, initial_phase=256)
        with self.assertRaises(ValueError):
            phrase_bank_estimate([], phases=1, existing_sample_bytes=0)


if __name__ == '__main__':
    unittest.main()
