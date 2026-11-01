#!/usr/bin/env python3
import unittest
from inspect_f_soundtest_titles import unpack_tsr, relative, title

class ResourceTests(unittest.TestCase):
    def test_literal_and_termination(self):
        self.assertEqual(unpack_tsr(bytes.fromhex('a0 41 0000 00')), b'A')
    def test_short_overlapping_reference(self):
        self.assertEqual(unpack_tsr(bytes.fromhex('82 41 ff 0000 00')), b'AAA')
    def test_long_overlapping_reference(self):
        self.assertEqual(unpack_tsr(bytes.fromhex('a8 41 fff9 0000 00')), b'AAAA')
    def test_extended_length(self):
        self.assertEqual(unpack_tsr(bytes.fromhex('a8 41 fff8 04 0000 00')), b'AAAAAA')
    def test_bounds_and_truncation(self):
        for data in ('', 'a0 41', '40 fff9', 'a0 41 0000 00 ff'):
            with self.assertRaises(ValueError):
                unpack_tsr(bytes.fromhex(data))
        with self.assertRaises(ValueError):
            unpack_tsr(bytes.fromhex('a8 41 fff8 04 0000 00'), limit=5)
    def test_entry_relative_not_table_relative(self):
        data = bytes.fromhex('00000008 00000006') + b'XXA\xff'
        self.assertEqual(relative(data, 0, 1, '>'), 10)
        self.assertEqual(title(data, relative(data, 0, 1, '>')), b'A')
        with self.assertRaises(ValueError):
            relative(data, 0, 3, '>')
        with self.assertRaises(ValueError):
            title(b'ABC', 0)

if __name__ == '__main__':
    unittest.main()
