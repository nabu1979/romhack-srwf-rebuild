import unittest
from timing_witness import inspect


def fixture(region=0):
    length, gaps = {0: (8904, 15), 9: (15120, 23)}[region]
    return dict(clock='observed-spu-output-sample', sample_rate=44100,
                provenance='SYNTHETIC UNIT FIXTURE, not actual capture',
                callback_samples=[10000 + 735*i for i in range(gaps+1)],
                notes=[dict(region=region, on_callback_index=0,
                            off_callback_index=gaps,
                            sample_silent_sample=10000+735+length,
                            koff_effect_sample=10000+735*gaps+735)])


class Tests(unittest.TestCase):
    def test_both_finite_witnesses(self):
        for region in (0, 9):
            result = inspect(fixture(region))
            self.assertEqual(result['status'], 'FINITE_WITNESSES_MEET_DECLARATIONS')
            self.assertFalse(result['universal_physical_timing_accepted'])
            self.assertEqual(result['notes'][0]['observed_endpoint_displacement_samples'], 0)

    def test_nominal_counter_refused(self):
        data = fixture(); data['clock'] = 'lpr_at_sample_735_counter'
        with self.assertRaises(ValueError): inspect(data)

    def test_missing_KOFF_not_inferred_from_audio(self):
        data = fixture(); del data['notes'][0]['koff_effect_sample']
        with self.assertRaises(ValueError): inspect(data)

    def test_short_callback_exposed_even_when_note_silent(self):
        data = fixture(); data['callback_samples'][1] -= 1
        result = inspect(data)
        self.assertEqual(result['minimum_observed_callback_gap_samples'], 734)
        self.assertEqual(result['status'], 'WITNESS_CONTRADICTS_DECLARATION')
        self.assertTrue(result['notes'][0]['sample_silent_before_or_at_KOFF'])

    def test_H_violation_is_separate_from_silence(self):
        data = fixture(); data['notes'][0]['sample_silent_sample'] += 1471
        result = inspect(data)
        self.assertFalse(result['notes'][0]['within_declared_H1470'])
        self.assertTrue(result['notes'][0]['sample_silent_before_or_at_KOFF'])

    def test_audible_KOFF_not_accepted(self):
        data = fixture(9)
        data['notes'][0]['sample_silent_sample'] = data['notes'][0]['koff_effect_sample'] + 1
        self.assertFalse(inspect(data)['notes'][0]['sample_silent_before_or_at_KOFF'])

    def test_invalid_and_unidentified_inputs(self):
        for field, value in [('sample_rate', 48000), ('provenance', ''), ('callback_samples', [1, 1])]:
            data = fixture(); data[field] = value
            with self.assertRaises(ValueError): inspect(data)
        data = fixture(); data['notes'][0]['region'] = 10
        with self.assertRaises(ValueError): inspect(data)


if __name__ == '__main__': unittest.main()
