import unittest

import route_a_capacity as cap


class CapacityTests(unittest.TestCase):
    def test_adpcm_rate(self):
        # 16 bytes / 28 samples / channel, stereo.
        self.assertEqual(cap.adpcm_bytes_per_second(22050), 25200)
        self.assertEqual(cap.adpcm_bytes_per_second(44100), 50400)
        self.assertAlmostEqual(cap.adpcm_bytes_per_second(32000), 36571.43, 2)

    def test_pitch(self):
        self.assertEqual(cap.spu_pitch(22050), (2048, 22050.0))
        self.assertEqual(cap.spu_pitch(44100), (4096, 44100.0))
        pitch, actual = cap.spu_pitch(32000)
        self.assertEqual(pitch, 2972)
        self.assertAlmostEqual(actual, 31998.34, 2)

    def test_disc_geometry(self):
        # F original is sector-pinned in tools/psf_trial_media.py.
        self.assertEqual(cap.DISCS["F"]["original_sectors"] * 2352, 536406528)
        # Final: trial raw minus inserted sectors.
        self.assertEqual((cap.DISCS["Final"]["original_sectors"] + 6957) * 2352,
                         574139664)
        self.assertEqual(cap.SECTORS_80MIN, 360000)

    def test_breakeven_ordering(self):
        for disc in ("F", "Final"):
            b = [cap.breakeven_avg_seconds(disc, r) for r in cap.RATES]
            self.assertGreater(b[0], b[1])
            self.assertGreater(b[1], b[2])
            reclaim = cap.breakeven_avg_seconds(
                disc, 44100, reclaim_bgm_archive=True)
            self.assertGreater(reclaim, b[2])
        # Final has more tracks and a larger original disc: tighter.
        self.assertLess(cap.breakeven_avg_seconds("Final", 44100),
                        cap.breakeven_avg_seconds("F", 44100))

    def test_load_time(self):
        # 2 s head at 44.1 kHz = 100800 user bytes = 50 sectors (ceil)
        # at 150 sectors/s.
        self.assertAlmostEqual(
            cap.load_seconds(cap.adpcm_bytes_per_second(44100) * 2),
            50 / 150, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
