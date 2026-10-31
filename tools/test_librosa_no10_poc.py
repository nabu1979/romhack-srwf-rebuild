"""Focused controls for PoC localization and onset accounting."""
import unittest
import numpy as np
from librosa_no10_poc import FS, HOP, NFFT, attenuation_control, match_onsets, power
import librosa


class PoCControls(unittest.TestCase):
    def test_timed_band_attenuation_is_localized(self):
        t = np.arange(FS * 2) / FS
        tone = .2 * np.sin(2 * np.pi * 1000 * t) + .2 * np.sin(2 * np.pi * 10000 * t)
        stereo = np.stack((tone, tone))
        altered = attenuation_control(stereo, 8000, 16000, .5, 1.5)
        original, candidate = power(stereo), power(altered)
        freq = librosa.fft_frequencies(sr=FS, n_fft=NFFT)
        times = librosa.frames_to_time(np.arange(original.shape[1]), sr=FS, hop_length=HOP)
        high, low = (freq >= 8000) & (freq < 16000), (freq >= 500) & (freq < 1500)
        inside, outside = (times >= .7) & (times < 1.3), (times >= .1) & (times < .4)

        def db(band, interval):
            return 10 * np.log10(candidate[band][:, interval].sum() / original[band][:, interval].sum())

        self.assertLess(db(high, inside), -10)
        self.assertGreater(db(high, outside), -.1)
        self.assertGreater(db(low, inside), -.1)

    def test_onsets_are_matched_one_to_one(self):
        result = match_onsets(np.array([.1, .2, .4]), np.array([.11, .19, .8]))
        self.assertEqual(result['paired_count'], 2)
        self.assertEqual(result['reference_unmatched_s'], [.4])
        self.assertEqual(result['candidate_unmatched_s'], [.8])


if __name__ == '__main__':
    unittest.main()
