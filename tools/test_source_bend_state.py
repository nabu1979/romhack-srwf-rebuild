"""Asset-free source bend state fixtures; no sound synthesis."""
import unittest
from source_bend_state import BendState, bend_word, census


class BendTests(unittest.TestCase):
    def test_all_compressed_values(self):
        for r in range(14):
            semitones = 24 if r == 13 else r
            for v in range(128):
                self.assertEqual(bend_word(v << 7, r), (v - 64) * 4 * semitones)

    def test_fractional_signed_asr(self):
        # ASR truncates negative values toward minus infinity, not toward zero.
        for r in range(1, 14):
            self.assertLess(bend_word(8191, r), 0)
            self.assertEqual(bend_word(8193, r), 0)
        self.assertEqual(bend_word(8191, 7), -3)
        self.assertEqual(bend_word(8191, 11), -3)
        for r in range(14):
            values = [bend_word(v, r) for v in range(16384)]
            self.assertEqual(values, sorted(values))
            self.assertTrue(all(-32768 <= v <= 32767 for v in values))

    def test_program_change_and_loop_carry(self):
        s = BendState([2, 12])
        self.assertEqual(s.words, [0] * 16)
        self.assertEqual(s.bend(0, 96), 256)
        self.assertTrue(s.program(0, 1))
        self.assertEqual(s.words[0], 256)  # new note still receives prior word
        self.assertNotEqual(s.words[0], bend_word(96 << 7, 12))
        self.assertEqual(s.bend(0, 96), 1536)  # both old and new voices use this
        self.assertNotEqual(s.words[0], bend_word(96 << 7, 2))
        # Loop pointer moves only; do not reconstruct BendState or restore start.
        self.assertEqual((s.programs[0], s.words[0], s.raw[0]), (1, 1536, 96))
        self.assertFalse(s.program(0, 127))
        self.assertEqual((s.programs[0], s.words[0]), (1, 1536))
        self.assertEqual(s.words[1], 0)
        self.assertEqual(s.bend(0, 64), 0)

    def test_census_observes_mismatch(self):
        def region(offset):
            return dict(valid=True, sample_in_bounds=True, key_low=0, key_high=127,
                        region_offset=offset, sample_relative_offset=offset,
                        pcm_bits=16, pcm_frames=16, loop_start_frames=0,
                        loop_mode=0, unity_key=60)
        bank = dict(instrument_count=2, instruments=[
            dict(program=i, pitchbend_range=r, regions=[region(i)], volume_bias=0)
            for i, r in enumerate([2, 12])])
        seq = dict(status='validated_first_loop', end_tick=10, loop_start_tick=2,
                   notes=[dict(event_order=3, tick=3, channel=0, key=60,
                               velocity=100, duration=20),
                          dict(event_order=5, tick=5, channel=0, key=60,
                               velocity=100, duration=20)],
                   events=[dict(event_order=0, tick=0, type='program', channel=0, value=0),
                           dict(event_order=1, tick=1, type='bend', channel=0, value=96),
                           dict(event_order=2, tick=2, type='loop_start'),
                           dict(event_order=4, tick=4, type='program', channel=0, value=1),
                           dict(event_order=6, tick=6, type='bend', channel=0, value=96),
                           dict(event_order=7, tick=10, type='loop_end')])
        result = census(seq, bank)
        self.assertEqual(result[0]['onset_word_differences'], 1)
        self.assertEqual(result[0]['active_gate_word_differences'], 1)
        self.assertEqual(result[1]['onset_word_differences'], 0)
        self.assertEqual(result[1]['active_gate_word_differences'], 1)
        self.assertEqual(result[1]['active_gate_checks'], 4)

    def test_reject_unknown(self):
        for value, r in [(-1, 0), (16384, 0), (8192, 14), (8192, 15)]:
            with self.assertRaises(ValueError):
                bend_word(value, r)
        for ranges in [[], [14], [0] * 129]:
            with self.assertRaises(ValueError):
                BendState(ranges)
        s = BendState([2])
        for ch, value in [(16, 64), (-1, 64), (0, 128), (0, -1)]:
            with self.assertRaises(ValueError):
                s.bend(ch, value)
        with self.assertRaises(ValueError):
            s.program(0, 128)


if __name__ == '__main__':
    unittest.main()
