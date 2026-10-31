#!/usr/bin/env python3
"""Compare isolated SS record-5 effect-return and paired PS mix spectra."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

EXPECTED = {
    'wet': '0ba79e944278e99f49060d7b3eb58759a47ed80372df07b56409595b3c39cb6c',
    'dry': '11fd5187d8bcd46e16f5cb6bdd52d875263d2527ff314dbc62a4b18f7d83eb76',
    'dry_metadata': 'ebaa6c25dffec38f449b868c0e99315f1531668231edfb16012d4d622fbfbf9f',
    'ps': 'd67d04e9857dbb8149e3d9c7fa88842996d293235a211889289c709f85cf35b0',
    'alignment_source': '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bands(audio):
    f, power = welch(audio, fs=44100, nperseg=2048, axis=0)
    return [float(power[(f >= a) & (f < b)].sum()) for a, b in
            ((0, 200), (200, 1000), (1000, 3000), (3000, 8000), (8000, 16000))]


def relative(a, b):
    return [round(float(10 * np.log10(y / x)), 2) for x, y in zip(a, b)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('wet', 'dry', 'dry-metadata', 'ps', 'alignment-source', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    for name, expected in EXPECTED.items():
        if sha(getattr(args, name)) != expected:
            raise ValueError(f'{name} identity mismatch')
    metadata = json.loads(args.dry_metadata.read_text())
    if metadata['mute_violation_observations'] != 0 or metadata['frames'] != 30 * 44100:
        raise ValueError('dry return-mute monitoring mismatch')
    spec = importlib.util.spec_from_file_location('ps_ss_compare', args.alignment_source)
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    wet, dry = compare.read(args.wet), compare.read(args.dry)
    rate, ps = wavfile.read(args.ps)
    if rate != 44100 or ps.ndim != 2 or ps.shape[1] != 2:
        raise ValueError('unexpected PS capture format')
    ps = ps.astype(float)
    reference = wet[:10 * rate]
    alignment = compare.compare(reference, ps)
    start = round(alignment['capture_start_seconds'] * rate)
    ps_window = ps[start:start + len(reference)]
    if len(ps_window) != len(reference):
        raise ValueError('short PS window')
    windows = []
    for start_s in (0, 10, 20):
        w = wet[start_s * rate:(start_s + 10) * rate]
        d = dry[start_s * rate:(start_s + 10) * rate]
        windows.append({'source_start_s': start_s, 'length_s': 10,
                        'dry_minus_wet_db': relative(bands(w), bands(d))})
    result = {'status': 'BOUNDED_ISOLATED_EFFECT_COMPARISON_NOT_PLAYBACK_FIX',
              'dry_mute_violation_observations': 0,
              'alignment': {'ps_start_s': alignment['capture_start_seconds'],
                            'envelope_correlation': alignment['shift_only_log_envelope_correlation'],
                            'chroma_cosine': alignment['shift_only_chroma_cosine']},
              'bands_hz': [[0, 200], [200, 1000], [1000, 3000], [3000, 8000], [8000, 16000]],
              'source_dry_vs_wet': windows,
              'ps_minus_ss_wet_db': relative(bands(reference), bands(ps_window)),
              'ps_minus_ss_dry_db': relative(bands(dry[:10 * rate]), bands(ps_window)),
              'limits': ['SS is an isolated original-driver emulator reference, not full-game or hardware capture.',
                         'Dry means muting all effect returns in that harness, not changing score notes or source buses.',
                         'One mixed PS AAC capture and shift-only alignment; gains, effects, codec and execution histories differ.',
                         'Frequency bands include harmonics and do not identify a missing note or instrument.',
                         'No captured audio, source media or private state is emitted.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
