"""Asset-free source Q8 boundary fixtures, not a playback test."""
import unittest
from source_note_clock import Event, NoteClock, loop_delta


class NoteClockTests(unittest.TestCase):
    def test_exact_zero_and_wire_order(self):
        clock = NoteClock([Event('a', 1), Event('b', 0), Event('c', 0), Event('d', 1)])
        log = clock.step(256, 256)
        self.assertEqual([x['tag'] for x in log], ['a', 'b', 'c'])
        self.assertEqual([x['residual'] for x in log], [0, 0, 0])
        self.assertEqual(clock.snapshot(), dict(call=1, next_event=3, remaining=256, gates=[]))

    def test_borrow_overshoot_and_catchup(self):
        clock = NoteClock([Event('a', 1), Event('b', 1), Event('c', 0), Event('d', 1)])
        log = clock.step(600, 600)
        self.assertEqual([(x['tag'], x['residual']) for x in log], [('a', -344), ('b', -88), ('c', -88)])
        self.assertEqual(clock.remaining, 168)
        self.assertEqual(clock.step(100, 100), [])
        self.assertEqual(clock.remaining, 68)
        self.assertEqual(clock.step(68, 68)[0]['residual'], 0)

    def test_old_gate_vs_new_tempo_increment(self):
        clock = NoteClock([Event('old', 0, 4), Event('new', 2, 4)])
        clock.step(256, 256)  # residual -256, old gate starts at 768
        self.assertEqual(clock.snapshot()['gates'][0]['remaining'], 768)
        log = clock.step(256, 512)  # old gate uses 256, new countdown uses 512
        self.assertEqual(log, [dict(type='event', tag='new', residual=-256)])
        self.assertEqual([g['remaining'] for g in clock.gates], [512, 768])
        self.assertEqual(clock.step(512, 512), [dict(type='off', tag='old', id=1)])
        self.assertEqual(clock.gates[0]['remaining'], 256)

    def test_new_due_gate_waits_until_next_isr(self):
        clock = NoteClock([Event('short', 0, 1), Event('control', 0)])
        log = clock.step(512, 512)
        self.assertEqual([x['type'] for x in log], ['event', 'event'])
        self.assertEqual(clock.gates[0]['remaining'], -256)
        self.assertEqual(clock.step(512, 512), [dict(type='off', tag='short', id=1)])

    def test_gate_off_precedes_note_and_pause(self):
        clock = NoteClock([Event('a', 0, 2), Event('b', 2, 2)])
        clock.step(256, 256)
        before = clock.snapshot()
        self.assertEqual(clock.step(256, 256, paused=True), [])
        self.assertEqual(clock.snapshot(), before)
        log = clock.step(256, 256)
        self.assertEqual([x['type'] for x in log], ['off', 'event'])
        self.assertEqual([x['tag'] for x in log], ['a', 'b'])

    def test_loop_delta_is_added_not_reset(self):
        self.assertEqual(loop_delta(7, 5), 12)
        clock = NoteClock([Event('tail', 1, 20), Event('loop-head', loop_delta(7, 5))])
        clock.step(300, 300)
        self.assertEqual(clock.remaining, 12 * 256 - 44)
        self.assertEqual(clock.gates[0]['remaining'], 20 * 256 - 44)
        log = clock.step(655, 655)
        self.assertEqual(log, [])
        self.assertEqual(clock.remaining, 12 * 256 - 44 - 655)

    def test_failures_are_transactional(self):
        clock = NoteClock([Event('a', 0), Event('b', 0)])
        before = clock.snapshot()
        with self.assertRaises(ValueError):
            clock.step(1, 1, event_budget=1)
        self.assertEqual(clock.snapshot(), before)
        for inc in [0, -1, 65536]:
            with self.assertRaises(ValueError):
                clock.step(inc, 1)
        with self.assertRaises(ValueError):
            NoteClock([Event('a', -1)])
        with self.assertRaises(ValueError):
            loop_delta(256, 0)
        crowded = NoteClock([Event(str(i), 0, 100) for i in range(33)])
        before = crowded.snapshot()
        with self.assertRaises(ValueError):
            crowded.step(1, 1)
        self.assertEqual(crowded.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
