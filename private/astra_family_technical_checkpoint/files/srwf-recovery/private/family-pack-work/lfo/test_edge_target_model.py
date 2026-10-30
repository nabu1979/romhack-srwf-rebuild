import unittest
from edge_target_model import Edge, EDGE_TICKS, target_word, service


class EdgeTargetTest(unittest.TestCase):
    def edge(self, **kw):
        x = dict(generation=2, epoch=99, voice=7, deadline=65000, high=True)
        x.update(kw)
        return Edge(**x)

    def run_edge(self, edge, now, **kw):
        x = dict(current_generation=2, current_epoch=99, current_voice=7,
                 committed_onset=True, allowed_lateness_ticks=96)
        x.update(kw)
        return service(edge, now, **x)

    def test_exact_clock_ratio(self):
        self.assertEqual(EDGE_TICKS, 0x3000)
        self.assertEqual(EDGE_TICKS * 8, 128 * 768)

    def test_wrap_compare_does_not_reset_phase(self):
        self.assertEqual(target_word(65000, 65000 + EDGE_TICKS,
                                     minimum_lead_ticks=96), 11752)

    def test_lateness_does_not_accumulate_drift(self):
        edge = self.edge()
        for lag in (1, 96, 0, 95, 42, 3):
            old = edge.deadline
            r = self.run_edge(edge, old + lag)
            self.assertEqual(r['status'], 'ONE_PITCH_INTENT')
            edge = r['next_edge']
            self.assertEqual(edge.deadline, old + EDGE_TICKS)

    def test_no_catchup_burst(self):
        for lag in (97, EDGE_TICKS, 10 * EDGE_TICKS):
            r = self.run_edge(self.edge(), 65000 + lag)
            self.assertEqual(r['status'], 'MISSED_DEADLINE_NO_WRITE')
            self.assertIsNone(r['next_edge'])

    def test_pending_native_onset_not_retriggered(self):
        self.assertEqual(self.run_edge(self.edge(), 65000,
                         committed_onset=False)['status'], 'PENDING_ONSET_NO_WRITE')

    def test_old_irq_cannot_grant_reassigned_voice(self):
        for kw in ({'current_generation': 3}, {'current_epoch': 100},
                   {'current_voice': 8}):
            self.assertEqual(self.run_edge(self.edge(), 65000, **kw)['status'],
                             'STALE_NO_WRITE')

    def test_early_callback_no_write(self):
        self.assertEqual(self.run_edge(self.edge(), 64999)['status'], 'EARLY_NO_WRITE')

    def test_compare_programming_lead_required(self):
        for d in (0, 1, 95, 65536):
            with self.assertRaises(ValueError):
                target_word(65000, 65000 + d, minimum_lead_ticks=96)

    def test_invalid_contract_rejected(self):
        with self.assertRaises(ValueError):
            self.run_edge(self.edge(), 65000, allowed_lateness_ticks=EDGE_TICKS)
        with self.assertRaises(ValueError):
            self.run_edge(self.edge(epoch=0), 65000)


if __name__ == '__main__':
    unittest.main()
