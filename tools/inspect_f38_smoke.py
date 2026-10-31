#!/usr/bin/env python3
"""Bounded private 38-candidate DuckStation smoke observations."""
import argparse
import ctypes
import hashlib
import importlib.util
import json
import struct
from pathlib import Path

import numpy as np
from scipy.io import wavfile

CORE = '254868fb084ba1cfffe653aa4db1fe47d9bb4b961df3499c4a221c2570e83032'
COMPARE = '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
CASES = {
    1: {'record': 49,
        'state': '02738591b66654f531ae2e8ed4a5156113f413dc61889a496f977a60ea3eddb8',
        'capture': '56e79b4ac773900e65827bc94542c09b4e3b09dc57514c4069c9e8739b5f9137',
        'reference': 'ea901b64b207fb37b45548054a7cfe21e8755ea18ab1443cd4f80de5dc7022f7'},
    22: {'record': 19,
         'state': '14375ed8dde995ab642d871c4f4d87dd5218d7213fff3ae01013be6210dcb2ca',
         'capture': 'fc4cf029ab680ff27f0bba4f2f269734759cf2642fd3841c8e0d88b29f2ab229',
         'reference': '6abbf4492ed0e888ce71b8540eb0fba6d9d80018d63805f7d9bb9efe828595ca'},
    29: {'record': 23,
         'state': '318004cbce11f837a9edd3f292f2928b6dfa414a884bcc02bd8244e5f82c6fd8',
         'capture': 'd38779c7f583612016a14e39f570c0fd9c25269aea28270c8f482f2d2197fde6',
         'reference': 'e1481ed96626232799e708896630e71c2590960663ead12ac6227101cbc9ce2e'},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--number', required=True, type=int, choices=sorted(CASES))
    for name in ('state', 'core', 'capture', 'reference', 'alignment-source', 'out'):
        p.add_argument('--' + name, required=True, type=Path)
    args = p.parse_args()
    case = CASES[args.number]
    for path, expected in ((args.state, case['state']), (args.core, CORE),
                           (args.capture, case['capture']), (args.reference, case['reference']),
                           (args.alignment_source, COMPARE)):
        if sha(path) != expected:
            raise ValueError('input identity mismatch')
    raw, core = args.state.read_bytes(), args.core.read_bytes()
    if raw[:4] != b'DUCC' or struct.unpack_from('<I', raw, 4)[0] != 92:
        raise ValueError('unexpected desktop state')
    ctype, compressed, length, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or length > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(length)
    if lib.ZSTD_decompress(dst, length, src, compressed) != length:
        raise ValueError('decompression failed')
    data = dst.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('unexpected RAM')
    ram = bus + 71
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[ram + 0x200000 + off:ram + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident core window mismatch')
    status = struct.unpack_from('<7I4B', data, ram + 0x46bd60)
    fault, active = struct.unpack_from('<II', data, ram + 0x46eee4)
    if (status[5], status[8], status[10], fault, active) != (case['record'], 1, 0, 0, 1):
        raise ValueError('unexpected player binding or fault')
    spec = importlib.util.spec_from_file_location('smoke_compare', args.alignment_source)
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    reference = compare.read(args.reference)[:10 * 44100]
    rate, capture = wavfile.read(args.capture)
    if rate != 44100 or capture.ndim != 2 or capture.shape[1] != 2:
        raise ValueError('unexpected capture audio')
    capture = capture.astype(float)
    alignment = compare.compare(reference, capture)
    rms = float(np.sqrt(np.mean(capture[10 * rate:20 * rate] ** 2)))
    result = {'status': 'BOUNDED_38_CANDIDATE_SMOKE_NOT_ACCEPTANCE',
              'sound_test_number': args.number, 'ss_record': status[5],
              'bound': status[8], 'player_fault': status[10], 'trial_fault': fault,
              'same_core_code_windows': 5, 'ram_bytes': 0x800000,
              'capture_rms_10_to_20_s': rms,
              'alignment': {k: alignment[k] for k in ('capture_start_seconds',
                  'shift_only_log_envelope_correlation', 'shift_only_chroma_cosine')},
              'limits': ['One observed selection or transition per case; not a full transition matrix.',
                         'Reference is isolated SS driver emulation, not hardware or full-game capture.',
                         'PC DuckStation capture used a Null audio backend and AAC; fidelity is not established.',
                         '38 candidates include experimental song mapping and effect policy, not all F songs.',
                         'Screenshots, media, state and audio are not exported.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
