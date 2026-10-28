"""Synthetic layout fixtures contain no extracted game data."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from ps1_analysis_compare import compare, extents


def record():
    seq = b'pQES' + bytes.fromhex('00000001006007a1200402')
    for key in range(60, 68):
        seq += bytes([0, 0x90, key, 64])
    seq += bytes([0, 0xff, 0x2f])
    return struct.pack('<II', 8 + len(seq), 8 + len(seq)) + seq + b'pBAV'


def archive(layout):
    r = record()
    if layout == 'paired':
        # Two explicit records separated by a gap: gap is NOT a third record.
        points = [16, 16 + len(r), 21 + len(r), 21 + 2 * len(r)]
        body = r + b'\0' * 5 + r
    else:
        # Three boundary pointers describe exactly two records.
        points = [12, 12 + len(r), 12 + 2 * len(r)]
        body = r + r
    return b''.join(struct.pack('<I', p - 4 * i) for i, p in enumerate(points)) + body


class LayoutTests(unittest.TestCase):
    def test_paired_gap_is_not_sequence(self):
        size, rows = extents(archive('paired'), 'paired')
        self.assertEqual((size, len(rows)), (16, 2))
        self.assertEqual(rows[1][0] - rows[0][1], 5)

    def test_boundary_sentinel_not_sequence(self):
        size, rows = extents(archive('boundaries'), 'boundaries')
        self.assertEqual((size, len(rows)), (12, 2))
        self.assertEqual(rows[-1][1], len(archive('boundaries')))

    def test_layout_is_mandatory(self):
        with self.assertRaises(TypeError):
            compare('unused', 'unused')
        with self.assertRaises(ValueError):
            extents(archive('paired'), None)

    def test_bad_pointers_fail(self):
        for points in ([16, 18, 17, 20], [16, 18, 19, 1000]):
            b = b''.join(struct.pack('<I', p - i * 4) for i, p in enumerate(points)) + b'\0' * 20
            with self.assertRaises(ValueError):
                extents(b, 'paired')
        with self.assertRaises(ValueError):
            extents(archive('boundaries'), 'paired')

    def test_reports_count_without_identity_claim(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            metadata = p / 'ss.json'
            notes = [{'channel': 0, 'key': k} for k in range(60, 68)]
            metadata.write_text(json.dumps({'records': [{'notes': notes}, {'notes': notes}]}))
            for layout in ('paired', 'boundaries'):
                original = archive(layout)
                path = p / 'archive.bin'
                path.write_bytes(original)
                report = compare(path, metadata, layout=layout)
                self.assertEqual(report['counts']['archive_intervals'], 2)
                self.assertEqual(report['counts']['parsed_sequences'], 2)
                self.assertFalse(report['heuristic']['calibrated_identity_confidence'])
                for r in report['results']:
                    self.assertEqual(r['top_tied_count'], 2)
                    self.assertFalse(r['identity_verified'])
                    self.assertFalse(r['triage_threshold_pass'])
                self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
