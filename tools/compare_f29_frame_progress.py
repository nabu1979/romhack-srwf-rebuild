#!/usr/bin/env python3
"""Compare two private No.29 frame intervals; not a hardware benchmark."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

EXPECTED = {
    'native_start': 'fdf26c342da1f79af6ceabeefe8e5ef32ac7454ad17c4020edd4ee1357403e54',
    'native_end': 'db364ca1685b8fe27e5c781e8850a5672d42f11103bc5e5d21fc4fbb882314ff',
    'converted_start': '318004cbce11f837a9edd3f292f2928b6dfa414a884bcc02bd8244e5f82c6fd8',
    'converted_end': 'fc55e59149424d9d83243aaf3a2b0894a9d6e9c0ed576f080cf61a0c118fab18',
    'native_core': '8991f593d8d50c36daaeaac2ff9a5251be40ac968643813302af7f8f2a6dfce7',
    'converted_core': '254868fb084ba1cfffe653aa4db1fe47d9bb4b961df3499c4a221c2570e83032',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fields(path, core, converted):
    raw = path.read_bytes()
    if raw[:4] != b'DUCC' or struct.unpack_from('<I', raw, 4)[0] != 92:
        raise ValueError('unexpected desktop state')
    ctype, compressed, size, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or size > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected compression geometry')
    z = ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    z.ZSTD_decompress.restype = ctypes.c_size_t
    src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(size)
    if z.ZSTD_decompress(dst, size, src, compressed) != size:
        raise ValueError('decompression failed')
    data = dst.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('unexpected RAM')
    start = bus + 71
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[start + 0x200000 + off:start + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident core mismatch')

    def word(address):
        return struct.unpack_from('<I', data, start + (address & 0x1fffffff))[0]

    def byte(address):
        return data[start + (address & 0x1fffffff)]

    status = 0x8046bd60 if converted else 0x8036ecc0
    main = 0x80472a20 if converted else 0x80375980
    return {'vsync': word(0x8012eba4), 'main_frames': word(main), 'source_steps': word(status + 4),
            'record': word(status + 20), 'bound': byte(status + 29)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*EXPECTED, 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    args = p.parse_args()
    for name, expected in EXPECTED.items():
        if sha(getattr(args, name)) != expected:
            raise ValueError(f'{name} identity mismatch')
    a = fields(args.native_start, args.native_core.read_bytes(), False)
    b = fields(args.native_end, args.native_core.read_bytes(), False)
    c = fields(args.converted_start, args.converted_core.read_bytes(), True)
    d = fields(args.converted_end, args.converted_core.read_bytes(), True)
    if (a['bound'], b['bound'], c['bound'], d['bound'], c['record'], d['record']) != (0, 0, 1, 1, 23, 23):
        raise ValueError('unexpected player state')

    def interval(x, y):
        frames, ticks, steps = (y[k] - x[k] for k in ('main_frames', 'vsync', 'source_steps'))
        if min(frames, ticks, steps) < 0 or not ticks:
            raise ValueError('counter ordering invalid')
        return {'main_frames': frames, 'vertical_syncs': ticks, 'source_steps': steps,
                'frames_per_vsync': round(frames / ticks, 4), 'nominal_game_fps': round(60 * frames / ticks, 2)}

    result = {'status': 'BOUNDED_29_FRAME_PROGRESS_NOT_BENCHMARK',
              'native_f22': interval(a, b), 'converted_f38': interval(c, d),
              'limits': ['Different builds, playback state and musical phases; only one short interval per case.',
                         'Desktop DuckStation with 8 MiB and CPU overclock disabled; not Android or hardware.',
                         'The 60 Hz multiplication is nominal; main counter increments are not a direct rendering profiler.',
                         'No timing cause, optimization benefit or release-quality claim is established.',
                         'Media and state bytes are not emitted.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
