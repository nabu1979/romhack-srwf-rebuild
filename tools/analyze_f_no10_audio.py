#!/usr/bin/env python3
"""Bounded No.10 stereo band comparison, not source-voice isolation."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

FS = 44100
COMPARE_SHA = '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
INPUTS = {
    'ss-record5.wav': '0ba79e944278e99f49060d7b3eb58759a47ed80372df07b56409595b3c39cb6c',
    'ps-capture.wav': '73b9498acbaebeedf3422081ff5fa2a25c077fee99c5555cfe06311952845f8b',
    'ss-aac-control.wav': '22faeca75428bd117f814909bc8196edea4ebc7edcb30154543457f7711a5410',
}
BANDS = ((0, 200), (200, 1000), (1000, 3000), (3000, 8000), (8000, 16000))


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def band_energy(audio, low, high):
    window = np.hanning(len(audio))
    fft = np.fft.rfft(audio * window[:, None], axis=0)
    freq = np.fft.rfftfreq(len(audio), 1 / FS)
    return float(np.sqrt(np.sum(np.abs(fft[(freq >= low) & (freq < high)]) ** 2)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    root = args.workspace.resolve(strict=True)
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(root):
        ap.error('output must be a fresh path within the private workspace')
    private = root / 'srwf-recovery/private'
    compare_path = private / 'effect-diagnostic/compare_audio.py'
    if sha(compare_path) != COMPARE_SHA:
        raise ValueError('comparison source identity mismatch')
    spec = importlib.util.spec_from_file_location('no10_compare', compare_path)
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    folder = private / 'no10-reference'
    for name, expected in INPUTS.items():
        if sha(folder / name) != expected:
            raise ValueError('audio identity mismatch: ' + name)
    reference, capture, control = (compare.read(folder / n) for n in INPUTS)
    reference = reference[:10 * FS]
    control = control[:10 * FS]
    alignment = compare.compare(reference, capture[30 * FS:])
    offset = 30 + alignment['capture_start_seconds']
    start = round(offset * FS)
    actual = capture[start:start + len(reference)]
    if len(actual) != len(reference) or len(control) != len(reference):
        raise ValueError('insufficient aligned audio')
    rows = []
    for low, high in BANDS:
        a = band_energy(reference, low, high)
        b = band_energy(actual, low, high)
        c = band_energy(control, low, high)
        if min(a, b, c) <= 0:
            raise ValueError('empty frequency band')
        rows.append({'hz': [low, high], 'ps_over_ss_db': 20 * math.log10(b / a),
                     'aac_control_over_ss_db': 20 * math.log10(c / a)})
    report = {'status': 'BOUNDED_MIXED_AUDIO_COMPARISON_NOT_VOICE_ISOLATION',
              'inputs_sha256': INPUTS, 'capture_offset_seconds': offset,
              'alignment': alignment, 'band_results': rows,
              'limits': ['SS is an isolated original-driver render with reconstructed host state, not full-game or hardware audio.',
                         'PS is an AAC recording of the separately reconstructed 22-candidate build, not Preview08.',
                         'The local AAC control uses a similar bitrate, not necessarily the same encoder settings.',
                         'One selected 10-second mixed interval; a frequency band includes harmonics and does not identify a missing instrument.',
                         'SS and PS global gain, effect/mixer state, timing, and voice allocation differ. No subjective fidelity or audio-fix claim.']}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
