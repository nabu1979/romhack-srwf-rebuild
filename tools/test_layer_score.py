"""Asset-free fixtures for host-only SFSC v2; no production or media changes."""
import copy
import struct
import unittest
from layer_score import encode, decode, HEADER

PROFILE = dict(program_count=2, sample_count=1,
               regions=[dict(program=0, sample=0), dict(program=1, sample=0)])
HEADER_ARGS = dict(ppqn=44100, loop_start_tick=5, end_tick=100)


def note(region=0, tick=5):
    return dict(type='note', tick=tick, channel=3, key=60, velocity=80,
                program=region, sample=0, pitch=4096, region=region, duration=120)


def pack(rows, **kw):
    return encode(rows, profile=PROFILE, **dict(HEADER_ARGS, **kw))


def framed(body, count=1, version=2):
    return HEADER.pack(b'SFSC', version, 44100, 5, 100, count, len(body)) + body


class LayerScoreTests(unittest.TestCase):
    def test_two_layers_shared_pcm_order(self):
        rows = [dict(type='tempo', tick=0, value=1000000), note(1), note(0)]
        h, out = decode(pack(rows), profile=PROFILE)
        self.assertEqual(h, HEADER_ARGS)
        self.assertEqual(out, rows)
        self.assertEqual([r['region'] for r in out[1:]], [1, 0])
        self.assertGreater(out[-1]['tick'] + out[-1]['duration'], h['end_tick'])

    def test_controls_same_tick_order(self):
        rows = [dict(type='controller', tick=5, channel=3, controller=7, value=100),
                dict(type='program', tick=5, channel=3, value=127),
                dict(type='bend', tick=5, channel=3, value=64), note()]
        self.assertEqual(decode(pack(rows), profile=PROFILE)[1], rows)

    def test_region_is_16bit(self):
        p = dict(program_count=1, sample_count=1,
                 regions=[dict(program=0, sample=0) for _ in range(300)])
        n = note(); n['region'] = 299
        b = encode([n], profile=p, **HEADER_ARGS)
        self.assertEqual(decode(b, profile=p)[1], [n])

    def test_all_truncations(self):
        b = pack([note(), note(1)])
        for end in range(len(b)):
            with self.assertRaises(ValueError):
                decode(b[:end], profile=PROFILE)
        body = b[HEADER.size:]
        for end in range(len(body)):
            with self.assertRaises(ValueError):
                decode(framed(body[:end], 2), profile=PROFILE)

    def test_version_unknown_trailing_and_count(self):
        b = pack([note()])
        for offset, value in [(4, 1), (4, 3), (20, 100001), (20, 2)]:
            bad = bytearray(b); struct.pack_into('<I', bad, offset, value)
            with self.assertRaises(ValueError): decode(bad, profile=PROFILE)
        for body in [b'\0\x60', b'\0\x51\0\0\0\1', b'\x90\x80\x80\x80\0\x50\1\0\0\0', b'\x80\0\x50\1\0\0\0']:
            with self.assertRaises(ValueError): decode(framed(body), profile=PROFILE)
        with self.assertRaises(ValueError): decode(b + b'\0', profile=PROFILE)

    def test_note_bounds_and_profile_consistency(self):
        for field, value in [('region', 2), ('region', -1), ('sample', 1),
                             ('program', 2), ('program', 1), ('pitch', 0),
                             ('pitch', 0x4000), ('key', 128), ('velocity', 0),
                             ('velocity', 128), ('channel', 16), ('duration', 0),
                             ('duration', 0xffffffff), ('tick', 101), ('key', True)]:
            n = note(); n[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError): pack([n])
        for field, value in [('program_count', 0), ('sample_count', 257), ('regions', [])]:
            p = copy.deepcopy(PROFILE); p[field] = value
            with self.assertRaises(ValueError): encode([note()], profile=p, **HEADER_ARGS)

    def test_decode_fields_validated(self):
        b = bytearray(pack([note()]))
        # dt1, tag1, key/velocity/program/sample/pitch2/region2.
        for offset, value in [(30, 128), (31, 0), (32, 2), (33, 1)]:
            bad = bytearray(b); bad[offset] = value
            with self.assertRaises(ValueError): decode(bad, profile=PROFILE)
        bad = bytearray(b); struct.pack_into('<H', bad, 36, 2)
        with self.assertRaises(ValueError): decode(bad, profile=PROFILE)

    def test_control_and_header_ranges(self):
        for r in [dict(type='controller', tick=0, channel=0, controller=128, value=0),
                  dict(type='controller', tick=0, channel=0, controller=7, value=128),
                  dict(type='bend', tick=0, channel=0, value=-1),
                  dict(type='bend', tick=0, channel=0, value=128),
                  dict(type='program', tick=0, channel=0, value=128),
                  dict(type='tempo', tick=0, value=0), dict(type='unknown', tick=0)]:
            with self.assertRaises(ValueError): pack([r])
        for kw in [dict(ppqn=0), dict(end_tick=0), dict(loop_start_tick=100)]:
            with self.assertRaises(ValueError): pack([note()], **kw)
        with self.assertRaises(ValueError): pack([note(tick=10), note(tick=5)])

    def test_v1_codec_unchanged_and_not_accepted(self):
        from compact_trial_score import encode as v1_encode
        e = dict(ppqn=44100, loop_start_tick=5, end_tick=100,
                 tempos=[], controls_and_flow=[], notes=[dict(tick=5,event_order=0,
                 bank=0,channel=3,key=60,velocity=80,program=0,sample_id=0,
                 spu_pitch_register=4096,duration=120)])
        before = v1_encode(e)
        pack([note()])
        self.assertEqual(v1_encode(e), before)
        self.assertEqual(struct.unpack_from('<I', before, 4)[0], 1)
        with self.assertRaises(ValueError): decode(before, profile=PROFILE)


if __name__ == '__main__':
    unittest.main()
