#!/usr/bin/env python3
"""Compare the bounded, private No.10 one-sample A/B captures."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, welch
from analyze_f_no10_sample8 import HASHES, digest

EXPECTED = {
    'base_wav': 'd67d04e9857dbb8149e3d9c7fa88842996d293235a211889289c709f85cf35b0',
    'test_wav': '803139f8421839c6ca815681be4728625cc2649a272128b7161c4660cf74eaf4',
    'base_state': '69c662a6e2e516e9ec1e32172f0bbfa23689b08111b2e6162aabbb369d013704',
    'test_state': 'a8517eeedc2cc05600b63152b4d395edfa843f2ae5dd56d9957756d2ea5e30e9',
    'test_image': 'bdfe2f221d7e855f2428db1b08e5b7e6f300f3d2dc56f4724a078e44f8d07d8b',
    'base_samples': HASHES['samples'], 'instruments': HASHES['instruments'],
}


def state_fields(path, old, new):
    raw = path.read_bytes()
    if raw[:4] != b'DUCC' or struct.unpack_from('<I', raw, 4)[0] != 92:
        raise ValueError('unexpected desktop state format')
    ctype, compressed, size, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or size > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(dst, size, src, compressed) != size:
        raise ValueError('state decompression failed')
    data = dst.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('unexpected RAM')
    ram = data[bus + 71:bus + 71 + 0x800000]
    status = struct.unpack_from('<7I4B', ram, 0x36ecc0)
    return {'old_sample_ram_matches': ram.count(old), 'new_sample_ram_matches': ram.count(new),
            'old_sample_state_matches': data.count(old), 'new_sample_state_matches': data.count(new),
            'record': status[5], 'bound': status[8], 'player_fault': status[10]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('base-wav', 'test-wav', 'base-state', 'test-state', 'test-image', 'base-samples', 'instruments', 'out'):
        p.add_argument('--' + name, required=True, type=Path)
    args = p.parse_args()
    paths = {name: getattr(args, name) for name in EXPECTED}
    for name, path in paths.items():
        if digest(path) != EXPECTED[name]:
            raise ValueError(f'{name} identity mismatch')
    meta = next(s for s in json.loads(args.instruments.read_text())['samples'] if s['sample_id'] == 8)
    samples = args.base_samples.read_bytes()
    old = samples[meta['bank_offset']:meta['bank_offset'] + meta['adpcm_size']]
    with args.test_image.open('rb') as stream:
        stream.seek(1892 * 2352)
        sectors = [stream.read(2352), stream.read(2352)]
    new = (sectors[0][24:2072] + sectors[1][24:2072])[184:184 + len(old)]
    if hashlib.sha256(new).hexdigest() != '909b696387f1beec376668469981ff395171fbcbf0c3a815be56d93b3f59b26f':
        raise ValueError('experimental sample mismatch')
    base, test = state_fields(args.base_state, old, new), state_fields(args.test_state, old, new)
    if (base['old_sample_ram_matches'], base['new_sample_ram_matches'], test['old_sample_ram_matches'],
        test['new_sample_ram_matches'], base['record'], test['record'], base['bound'], test['bound'],
        base['player_fault'], test['player_fault']) != (1, 0, 0, 1, 5, 5, 1, 1, 0, 0):
        raise ValueError('unexpected loaded sample or player status')
    rate, a = wavfile.read(args.base_wav)
    rate2, b = wavfile.read(args.test_wav)
    if rate != 44100 or rate2 != rate or a.ndim != 2 or b.ndim != 2 or a.shape[1] != 2 or b.shape[1] != 2:
        raise ValueError('unexpected decoded recording format')
    # One shared shift aligns the entire mixed audio. No gain adjustment or time warp.
    a, b = a.astype(float).mean(axis=1), b.astype(float).mean(axis=1)
    reference, search = a[10 * rate:20 * rate:4], b[8 * rate:22 * rate:4]
    scores = correlate(search, reference, mode='valid', method='fft')
    best = int(np.argmax(scores))
    offset = best * 4 - 2 * rate
    aligned = search[best:best + len(reference)]
    correlation = float(scores[best] / np.sqrt(np.dot(reference, reference) * np.dot(aligned, aligned)))
    windows = []
    for start, length in ((8, 5), (10, 10), (15, 10), (20, 8)):
        x = a[start * rate:(start + length) * rate]
        y = b[start * rate + offset:(start + length) * rate + offset]
        if len(x) != len(y):
            raise ValueError('short aligned window')
        frequency, left = welch(x, rate, nperseg=2048)
        _, right = welch(y, rate, nperseg=2048)
        diffs = []
        for lo, hi in ((0, 200), (200, 1000), (1000, 3000), (3000, 8000), (8000, 16000)):
            select = (frequency >= lo) & (frequency < hi)
            diffs.append(round(float(10 * np.log10(right[select].sum() / left[select].sum())), 3))
        windows.append({'base_start_s': start, 'length_s': length, 'test_minus_base_db': diffs})
    result = {'status': 'BOUNDED_PRIVATE_AUDIO_AB_NOT_A_FIX', 'base_state': base, 'test_state': test,
              'candidate_offset_samples': offset, 'mono_alignment_correlation': round(correlation, 4),
              'bands_hz': [[0, 200], [200, 1000], [1000, 3000], [3000, 8000], [8000, 16000]],
              'windows': windows,
              'limits': ['One transition and one capture per image; windows come from the same mixed recording.',
                         'AAC compression, prior playback history, emulator scheduling and mixed voices confound small differences.',
                         'Sample presence in RAM does not prove how often or loudly it sounded.',
                         'No isolated stem, subjective assessment or full-song improvement is established.',
                         'Audio, screenshots, game assets and state bytes are not exported.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
