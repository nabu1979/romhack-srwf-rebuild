"""Mathematical property tests against pinned clock formulas, not emulator QA."""
import random
import unittest
from physical_clock_bound import interval_lower_bound, sequence_lower_bound


class Tests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(interval_lower_bound(100, 100), 0)
        self.assertEqual(interval_lower_bound(65000, 100), 0)
        self.assertEqual(interval_lower_bound(100, 363), 730)
        self.assertEqual(interval_lower_bound(0, 65535), interval_lower_bound(0, 1026))

    def test_fixed_clock_all_16bit_initial_counts(self):
        # For every possible COUNT origin, sample clock/line phases and read lag
        # vary deterministically. Includes natural overflow, PAL and NTSC clocks.
        rng = random.Random(19409)
        for initial in range(65536):
            line = (3406, 3413)[initial & 1]
            rate = (709379, 715909)[(initial >> 1) & 1]
            old_gpu_phase = rng.randrange(line)
            fraction = rng.randrange(451584)
            cpu_ticks = rng.randrange(0, 2_000_000)
            gpu_advance = (cpu_ticks * rate + fraction) // 451584
            edges = (old_gpu_phase + gpu_advance) // line
            lag0, lag1 = rng.randrange(2), rng.randrange(2)
            previous = (initial - lag0) & 65535
            current = (initial + edges - lag1) & 65535
            actual_spu = (cpu_ticks + rng.randrange(768)) // 768
            self.assertLessEqual(interval_lower_bound(previous, current), actual_spu)

    def test_zero_resets_and_multiple_wraps(self):
        rng = random.Random(19410)
        for _ in range(50000):
            initial = rng.randrange(65536)
            total_edges = rng.randrange(200000)
            # A reset discards all increments before it. Read synchronization can
            # leave0/1 uncounted edge. The true interval still includes them.
            after_reset = rng.randrange(total_edges + 1)
            previous = (initial - rng.randrange(2)) & 65535
            current = max(0, after_reset - rng.randrange(2)) & 65535
            # Minimum CPU duration for total_edges with arbitrary line phase,
            # fastest CRTC rate, and shortest supported static scanline.
            gpu_min = max(0, total_edges - 1) * 3406
            cpu_min = max(0, ((gpu_min - 1) * 451584) // 715909)
            self.assertLessEqual(interval_lower_bound(previous, current), cpu_min // 768)

    def test_telescoping_time_is_not_inferred_from_735(self):
        self.assertLess(sequence_lower_bound([100 + 263*i for i in range(16)]), 15 * 735)

    def test_invalid_counts(self):
        for a, b in [(-1, 1), (0, 65536), (False, 1), (0, 1.5)]:
            with self.assertRaises(ValueError): interval_lower_bound(a, b)


if __name__ == '__main__': unittest.main()
