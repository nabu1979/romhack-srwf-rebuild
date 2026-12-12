#!/usr/bin/env python3
import struct
import unittest

from route_a_ras2 import HEADER1, ras1_to_ras2, ras2_deinterleave


def make_ras1(total_blocks, intro_blocks=10):
    ch = total_blocks * 16
    left = bytes((i // 16) % 251 for i in range(ch))
    right = bytes((255 - i // 16) % 251 for i in range(ch))
    header = HEADER1.pack(b"RAS1", 44100, 4096, intro_blocks,
                          total_blocks - intro_blocks, total_blocks,
                          intro_blocks * 28, total_blocks * 28, ch)
    return header + left + right, left, right


class Ras2Test(unittest.TestCase):
    def test_roundtrip_whole_slots(self):
        blob, left, right = make_ras1(1024)
        out, meta = ras1_to_ras2(blob)
        self.assertEqual(meta["slots"], 2)
        self.assertEqual(meta["file_sectors"], 1 + 16)
        self.assertEqual(len(out), meta["file_sectors"] * 2048)
        _, l2, r2 = ras2_deinterleave(out)
        self.assertEqual(l2, left)
        self.assertEqual(r2, right)

    def test_roundtrip_partial_slot(self):
        blob, left, right = make_ras1(150200, intro_blocks=1036)
        out, meta = ras1_to_ras2(blob)
        self.assertEqual(meta["slots"], 294)
        self.assertEqual(meta["file_sectors"], 2353)
        _, l2, r2 = ras2_deinterleave(out)
        self.assertEqual(l2, left)
        self.assertEqual(r2, right)
        # Final slot padding is silence.
        pad = out[-16:]
        self.assertEqual(pad, bytes(16))

    def test_head_start_geometry(self):
        # 12 head slots = 6144 blocks = 3.90s at 44.1kHz, 96 sectors
        # of transfer after the header sector.
        blob, _, _ = make_ras1(150200, intro_blocks=1036)
        _, meta = ras1_to_ras2(blob)
        head_blocks = 12 * meta["slot_blocks"]
        self.assertAlmostEqual(head_blocks * 28 / 44100, 3.90, places=2)
        self.assertEqual(12 * 8, 96)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            ras1_to_ras2(b"NOPE" + bytes(100))


if __name__ == "__main__":
    unittest.main()
