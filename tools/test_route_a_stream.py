import math
import unittest

from route_a_stream import (direct_decode, encode_block_fast, pack_track,
                            simulate_ring, unpack_track)
from spu_adpcm import encode_block


def synth(frames, rate=44100):
    left, right = [], []
    for i in range(frames):
        t = i / rate
        left.append(round(14000 * math.sin(2 * math.pi * 220 * t)
                          + 7000 * math.sin(2 * math.pi * 554 * t)))
        right.append(round(12000 * math.sin(2 * math.pi * 330 * t + 0.7)
                           + 6000 * math.sin(2 * math.pi * 880 * t)))
    return left, right


class RouteAStreamTests(unittest.TestCase):
    def test_fast_encoder_matches_reference(self):
        import random
        rng = random.Random(20261212)
        for trial in range(60):
            pcm = [rng.randint(-32768, 32767) for _ in range(28)]
            history = (rng.randint(-32768, 32767), rng.randint(-32768, 32767))
            filters = (0,) if trial % 3 == 0 else range(5)
            self.assertEqual(encode_block_fast(pcm, history, filters),
                             encode_block(pcm, history, 0, filters))
    def test_ring_matches_direct_decode(self):
        # intro 0.5s, loop 1.0s at 22.05k; boundaries deliberately not
        # block-aligned.  (Kept short: the Python packer is the
        # reference, tools/route_a_encode.c is the fast path.)
        left, right = synth(22050 * 3 // 2 + 100, rate=22050)
        blob, meta = pack_track(left, right, 22050, 11026, 11026 + 22063)
        track = unpack_track(blob)
        self.assertEqual(meta["pitch"], 0x800)
        for ch in ("left", "right"):
            ref = direct_decode(track[ch], track["intro_blocks"],
                                track["total_blocks"], repeats=4)
            for ring, slot in ((2048, 512), (1024, 256), (512, 128)):
                out, stats = simulate_ring(
                    track[ch], track["intro_blocks"], track["total_blocks"],
                    repeats=4, ring_blocks=ring, slot_blocks=slot)
                self.assertEqual(out, ref)
                self.assertGreater(stats["refills"], 0)

    def test_loop_repeats_are_identical(self):
        left, right = synth(22050 * 3)
        blob, _ = pack_track(left, right, 22050, 22050, 22050 * 3)
        track = unpack_track(blob)
        out = direct_decode(track["left"], track["intro_blocks"],
                            track["total_blocks"], repeats=4)
        intro = track["intro_blocks"] * 28
        loop = track["loop_blocks"] * 28
        # Warm-up encoding: repeat passes converge to the stored
        # periodic solution (pass 3 == pass 4 here); the first entry
        # may differ in its first block (intro-end history transient).
        self.assertEqual(out[intro + 2 * loop:intro + 3 * loop],
                         out[intro + 3 * loop:intro + 4 * loop])

    def test_quality_and_size(self):
        left, right = synth(22050 * 3, rate=22050)
        blob, meta = pack_track(left, right, 22050, 22050, 22050 * 3)
        # 3 seconds stereo at 25200 B/s = 75600 bytes + 64 header,
        # within one block pair of alignment padding.
        self.assertLess(abs(meta["blob_bytes"] - 75664), 64)
        self.assertLess(meta["rmse_left"], 1200)
        self.assertLess(meta["rmse_right"], 1200)

    def test_rejects_bad_geometry(self):
        left, right = synth(1000)
        with self.assertRaises(ValueError):
            pack_track(left, right, 44100, 900, 900)
        with self.assertRaises(ValueError):
            pack_track(left, right[:-1], 44100, 100, 900)


if __name__ == "__main__":
    unittest.main(verbosity=2)
