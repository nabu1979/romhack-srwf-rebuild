import unittest

from audit_f_silent_notes import audit_phase


class SilentAuditTests(unittest.TestCase):
    def setUp(self):
        self.bank = {'instrument_count': 2, 'instruments': [
            {'regions': [{'key_low': 0, 'key_high': 40, 'region_offset': 10}]},
            {'regions': [{'key_low': 60, 'key_high': 80, 'region_offset': 20}]},
        ]}
        self.note = {'event_order': 3, 'tick': 12, 'duration': 5,
                     'channel': 9, 'key': 67, 'program': 1}
        self.phase = {'controls_and_flow': [], 'notes': [], 'silent_notes': [self.note],
                      'regions': [], 'final_program_state': [0] * 16}
        self.sidecar = [{'before_event_index': 0, 'tick': 12, 'duration': 5, 'channel': 9, 'key': 67}]

    def test_carried_state_overrides_stale_parser_metadata(self):
        result = audit_phase(self.phase, [0] * 16, self.bank, self.sidecar)
        self.assertEqual(result['silent_events'], 1)
        self.assertEqual(result['stale_parser_program_fields'], 1)

    def test_matching_source_region_must_not_be_silent(self):
        initial = [0] * 16
        initial[9] = 1
        with self.assertRaisesRegex(ValueError, 'matching source regions'):
            audit_phase(self.phase, initial, self.bank, self.sidecar)

    def test_incorrect_sidecar_is_rejected(self):
        wrong = [dict(self.sidecar[0], duration=4)]
        with self.assertRaisesRegex(ValueError, 'sidecar'):
            audit_phase(self.phase, [0] * 16, self.bank, wrong)


if __name__ == '__main__':
    unittest.main()
