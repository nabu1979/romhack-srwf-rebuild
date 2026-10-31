#!/usr/bin/env python3
"""Compare bounded counters in one exact F22 state and two private resumed states."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

from inspect_f22_freeze_state import CORE_SHA, STATE_SHA

EXPECTED = (STATE_SHA,
            '607e8dddce5a953c5cd074581005f029faaedeb5f7137f1f2ac3f6fdde11e736',
            '01075e496a2a9566d777d9d5b1b2ea9f0bb1f925267153a49e612aa50e9d2b43')


def inspect(path, expected, core):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    version = struct.unpack_from('<I', raw, 4)[0]
    if digest != expected or raw[:4] != b'DUCC' or version not in (82, 92):
        raise ValueError('state identity or version mismatch')
    ctype, compressed, length, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or length > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    source, target = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(length)
    if lib.ZSTD_decompress(target, length, source, compressed) != length:
        raise ValueError('decompression failed')
    data = target.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('8 MiB RAM marker mismatch')
    ram = bus + 71
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[ram + 0x200000 + off:ram + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident code does not match verified F22 candidate')

    def byte(addr):
        return data[ram + (addr & 0x1fffffff)]

    def word(addr):
        return struct.unpack_from('<I', data, ram + (addr & 0x1fffffff))[0]

    return {'sha256': digest, 'state_version': version,
            'frame': word(0x8012eba4), 'read_start_frame': word(0x8012efe0),
            'slot_state': word(0x80146818), 'slot_counter': word(0x80146820),
            'queue_count': byte(0x80145969), 'load_stage': byte(0x8014596a),
            'player_ticks': word(0x8036ecc0), 'trial_fault': word(0x80371e44)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original', required=True, type=Path)
    p.add_argument('--early', required=True, type=Path)
    p.add_argument('--late', required=True, type=Path)
    p.add_argument('--core', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    args = p.parse_args()
    core = args.core.read_bytes()
    if hashlib.sha256(core).hexdigest() != CORE_SHA:
        raise ValueError('bound core identity mismatch')
    rows = [inspect(path, sha, core) for path, sha in zip((args.original, args.early, args.late), EXPECTED)]
    if [(r['frame'], r['slot_state'], r['slot_counter'], r['queue_count'], r['load_stage']) for r in rows] != [
            (29433, 0x87, 2, 3, 1), (29794, 0x8a, 3, 0, 0), (30693, 0x8a, 3, 0, 0)]:
        raise ValueError('unexpected bounded transition')
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    result = {'status': 'BOUNDED_RESUME_OBSERVATION', 'original': rows[0], 'early': rows[1], 'late': rows[2],
              'limits': ['The supplied Android version-82 state was resumed on PC DuckStation writing version-92 states, using the locally verified CHD.',
                         'The state media path was unavailable and the booted local CHD was used.',
                         'Reloading and changing media may alter device state; this does not prove Android recovery.',
                         'No audio, SPU behavior, permanent freeze cause or fix is established.',
                         'Private save states, media, screenshots and RAM are not emitted.']}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
