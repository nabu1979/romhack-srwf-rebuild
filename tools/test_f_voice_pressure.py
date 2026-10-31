import unittest

from analyze_f_voice_pressure import gate_overlap


def note(tick, duration):
    return {"tick": tick, "duration": duration}


class GatePressureTests(unittest.TestCase):
    def test_same_tick_order_is_reported_both_ways(self):
        notes = [note(0, 10), note(10, 10)]
        self.assertEqual(gate_overlap(notes, False)["peak_planned_gates"], 1)
        self.assertEqual(gate_overlap(notes, True)["peak_planned_gates"], 2)

    def test_distinct_simultaneous_layers_are_counted(self):
        notes = [note(3, 5) for _ in range(25)]
        for order in (False, True):
            result = gate_overlap(notes, order)
            self.assertEqual(result["peak_planned_gates"], 25)
            self.assertEqual(result["first_peak_tick"], 3)
            self.assertEqual(result["onset_ticks_over_24"], 1)

    def test_nonpositive_gate_is_explicitly_omitted(self):
        result = gate_overlap([note(1, 0), note(2, -1), note(3, 2)], False)
        self.assertEqual(result["peak_planned_gates"], 1)
        self.assertEqual(result["nonpositive_duration_omitted"], 2)

    def test_negative_tick_is_refused(self):
        with self.assertRaises(ValueError):
            gate_overlap([note(-1, 2)], False)


if __name__ == "__main__":
    unittest.main()
