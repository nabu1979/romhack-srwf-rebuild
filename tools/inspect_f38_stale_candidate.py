#!/usr/bin/env python3
"""Verify private candidate-state identities and report bounded player fields."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

CORE = '5f7e0ee0f392c367349eb5e619b559eb59e30e59f13f8751551ee037b5335fc8'
BASELINE_CORE = '254868fb084ba1cfffe653aa4db1fe47d9bb4b961df3499c4a221c2570e83032'
STATES = {
    'title': ('ec8782acdd3cf7d26a5200a78871cad5b00b9ade48ae36388098efb7a6cd5073', 50),
    'no29_a': ('8ff99eec5b9bd2e1f922ab41792feb47d1d360f7110e6b55fda62769f92a7781', 23),
    'no29_b': ('cff21a0e2eceae0762fde84e6f393b463dbeea42bd3b81a5d9c150952340a775', 23),
    'no29_repeat': ('dfc3c4247ae130872d0da50285932b95ab31a6db638534a9288645fec5b5b363', 23),
    'no8': ('d12f599fb7ead2016f095b65f34ab31a5333673ed9e7aa6449218a6e77cdb745', 6),
    'no15': ('05dfdad7027033c4f744045915ee21c21dc8d52a6325858c7974b0d29081a5b6', 8),
    'no16': ('537084494dc85c4a6c66abbbc673a2773ce88c8da6561e56bfd2a6570268c70c', 7),
    'no16_later': ('0d92b87f234c8ff8786cbe3a51f62594de882270f858e97447671bdb8e819dc6', 7),
}
BASELINE = {
    'baseline_no8': ('5c655c64569c493b59c4f01200c5ce49ab6522c3672bfce7e667c1053e95c4d0', 6),
    'baseline_no15': ('c1606a5c3c6379d60fddaeb4a622b586f27801b354d450d9207b12fa7cd3c6ce', 8),
    'baseline_no16': ('562ac5acacb17c74ec24431e042d9981b4b63ea22613e37a338433281027a07e', 7),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fields(raw, core, baseline=False, f22=False, f41=False, f42=False):
    if raw[:4] != b'DUCC' or struct.unpack_from('<I', raw, 4)[0] != 92:
        raise ValueError('unexpected state format')
    kind, compressed, length, offset = struct.unpack_from('<4I', raw, 200)
    if kind != 2 or length > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    z = ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    z.ZSTD_decompress.restype = ctypes.c_size_t
    src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(length)
    if z.ZSTD_decompress(dst, length, src, compressed) != length:
        raise ValueError('decompression failed')
    data = dst.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('unexpected RAM')
    ram = bus + 71
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[ram + 0x200000 + off:ram + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident code mismatch')

    def at(addr, fmt):
        off = addr & 0x1fffffff
        if off + struct.calcsize(fmt) > 0x800000:
            raise ValueError('address outside 8 MiB RAM')
        return struct.unpack_from(fmt, data, ram + off)

    if sum((baseline, f22, f41, f42)) > 1:
        raise ValueError('select a single core layout')
    delta = 0x70 if baseline else (0xfd0a0 if f22 else (-0x30550 if f41 else (-0x32b20 if f42 else 0)))
    s = at(0x8046bdd0 - delta, '<7I4B')
    trial_fault, active = at(0x8046ef54 - delta, '<II')
    return {'ticks': s[0], 'source_steps': s[1], 'record': s[5], 'initialized': s[7],
            'bound': s[8], 'busy': s[9], 'fault': s[10], 'trial_fault': trial_fault,
            'custom_active': active, 'main_frames': at(0x80472a90 - delta, '<I')[0],
            'vsync': at(0x8012eba4, '<I')[0]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*STATES, *BASELINE, 'core', 'baseline_core', 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = p.parse_args()
    core, baseline_core = a.core.read_bytes(), a.baseline_core.read_bytes()
    if sha(core) != CORE or sha(baseline_core) != BASELINE_CORE or a.out.exists():
        raise ValueError('core mismatch or output exists')
    observed = {}
    for name, (expected, record) in STATES.items():
        raw = getattr(a, name).read_bytes()
        if sha(raw) != expected:
            raise ValueError(f'{name} identity mismatch')
        f = fields(raw, core)
        if (f['record'], f['initialized'], f['bound'], f['fault'], f['trial_fault'], f['custom_active']) != (record, 1, 1, 0, 0, 1):
            raise ValueError(f'{name} player mismatch')
        observed[name] = {'state_sha256': expected, **f}
    for name, (expected, record) in BASELINE.items():
        raw = getattr(a, name).read_bytes()
        if sha(raw) != expected:
            raise ValueError(f'{name} identity mismatch')
        f = fields(raw, baseline_core, baseline=True)
        if (f['record'], f['initialized'], f['bound'], f['fault'], f['trial_fault'], f['custom_active']) != (record, 1, 1, 0, 0, 1):
            raise ValueError(f'{name} player mismatch')
        observed[name] = {'state_sha256': expected, **f}
    x, y = observed['no29_a'], observed['no29_b']
    frames, syncs = y['main_frames'] - x['main_frames'], y['vsync'] - x['vsync']
    if frames <= 0 or syncs <= 0 or y['source_steps'] <= x['source_steps']:
        raise ValueError('music or frame counters did not advance')
    if observed['no16_later']['source_steps'] <= observed['no16']['source_steps']:
        raise ValueError('No.16 source steps did not advance after state resume')
    result = {'status': 'BOUNDED_F38_STALE_CANDIDATE_OBSERVATION', 'bound_core_sha256': CORE,
              'baseline_bound_core_sha256': BASELINE_CORE,
              'observed': observed, 'no29_interval': {'main_frames': frames, 'vsyncs': syncs,
              'nominal_fps': round(60 * frames / syncs, 2)},
              'limits': ['Two No.29 attempts share one title state; neither reproduces the exact old musical phase.',
                         'No.8 -> 15 -> 16 was one continuous trial followed by a state resume.',
                         'The same route also succeeded once in the baseline using a different title state.',
                         'Player state and counters do not prove audible correctness or all transitions.',
                         'Frame interval is one PC observation, not a controlled performance comparison.',
                         'No media, audio, screenshots or state contents are exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
