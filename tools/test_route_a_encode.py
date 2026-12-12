import math
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from route_a_stream import pack_track

HERE = Path(__file__).resolve().parent


class CEncoderTests(unittest.TestCase):
    def test_byte_identical_to_python_packer(self):
        frames = 22050  # 1 s at 22.05 kHz, intro 0.4 s
        left = [round(15000 * math.sin(i * 0.11) + 5000 * math.sin(i * 0.031))
                for i in range(frames)]
        right = [round(13000 * math.cos(i * 0.073)) for i in range(frames)]
        blob, _ = pack_track(left, right, 22050, 8821, frames)
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            subprocess.run(
                ["gcc", "-O2", "-std=c99", "-Wall", "-Wextra", "-Werror",
                 str(HERE / "route_a_encode.c"), "-o", str(td / "enc")],
                check=True)
            raw = b"".join(struct.pack("<hh", l, r)
                           for l, r in zip(left, right))
            (td / "in.raw").write_bytes(raw)
            out = subprocess.run(
                [str(td / "enc"), "22050", "8821", str(frames),
                 str(td / "in.raw"), str(td / "out.ras")],
                check=True, capture_output=True, text=True)
            self.assertEqual((td / "out.ras").read_bytes(), blob)
            self.assertIn('"blob_bytes":%d' % len(blob), out.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
