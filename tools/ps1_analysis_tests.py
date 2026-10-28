"""Synthetic event parser tests; not game-runtime acceptance."""
import unittest
from ps1_analysis_seq import parse

HEADER=b'pQES\x00\x00\x00\x01\x01\xe0\x07\xa1\x20\x04\x02'

class SeqTests(unittest.TestCase):
    def test_note_running_status_tempo_and_end(self):
        r=parse(HEADER+bytes([0,0x90,60,100,0x81,0,61,90,0,0xff,0x51,7,0xa1,0x20,0,0xff,0x2f]))
        self.assertEqual(r['ppqn'],480)
        self.assertEqual(r['events'][1],{'tick':128,'status':144,'data':[61,90]})
        self.assertEqual(r['events'][-1],{'tick':128,'end':True})
    def test_program_and_note_off(self):
        r=parse(HEADER+bytes([0,0xc0,4,0,0x80,60,0,0,0xff,0x2f]))
        self.assertEqual(r['events'][0]['data'],[4])
        self.assertEqual(r['events'][1]['status'],128)
    def test_bad_magic(self):
        with self.assertRaises(ValueError):parse(b'x'*15)
    def test_unknown_meta_is_rejected(self):
        with self.assertRaises(ValueError):parse(HEADER+bytes([0,0xff,0x7f]))
    def test_missing_status_is_rejected(self):
        with self.assertRaises(ValueError):parse(HEADER+bytes([0,60,100]))

if __name__=='__main__':unittest.main()
