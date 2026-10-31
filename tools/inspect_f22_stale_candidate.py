#!/usr/bin/env python3
"""Verify identified private F22 candidate Sound Test states."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from inspect_f38_stale_candidate import fields

CORE = 'ef5c1ed18ed2849829a604444cf271e27f35ca9d4414229162c8117491f5cab2'
STATES = {
    'title': ('65a42bc4c616ba999ed5626253ac063aab73b34742eb185ad784593b44b31f81', 50),
    'no8': ('8dd22f058901a17eb26794c75704f33b15bac192b8e2ebb6a50bb431c49e4704', 6),
    'no15': ('d03ec45e115c3f3aada00b8e488d5145fefbc630da939122c4a31d2355fb240a', 8),
    'no16': ('8f40956b04e664d3784b633a3d5c6343a3f97da2a4b787c977b86d56a79146b2', 7),
    'no16_later': ('7bc78c5feda1a320a233d5ab9428afda691b9f82364409c1ef420c86303eb187', 7),
    'recorded_no8': ('9b029d70839cf9a4b858d2aa2288f5468e2a380cdeeb08d813e25e3a93bdcbaa', 6),
    'recorded_no15': ('06f1438d9240d8838c4703ad8f25bc18032e0bdc1bd7e8ab4568412e80940518', 8),
    'recorded_no16': ('4ff1965e643681a78a61de6def03194a9726f56ee07d9217949c296eaf3f0eb8', 7),
}
CAPTURE = '6765f2e23ef404bade75b1f9c227fb34cfc7bca6eadf1e3c6dccc8b79c95514c'
DECODED = '143bb7cf475476d70f77acc1033a1df607fadd2e3d7a62559e9176b02415436c'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*STATES, 'core', 'capture', 'decoded', 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = p.parse_args()
    core = a.core.read_bytes()
    if sha(core) != CORE or a.out.exists():
        raise ValueError('core mismatch or output exists')
    observed = {}
    for name, (expected, record) in STATES.items():
        raw = getattr(a, name).read_bytes()
        if sha(raw) != expected:
            raise ValueError(f'{name} identity mismatch')
        f = fields(raw, core, f22=True)
        if (f['record'], f['initialized'], f['bound'], f['fault'], f['trial_fault'], f['custom_active']) != (record, 1, 1, 0, 0, 1):
            raise ValueError(f'{name} player mismatch')
        observed[name] = {'state_sha256': expected, **f}
    if observed['no16_later']['source_steps'] <= observed['no16']['source_steps']:
        raise ValueError('No.16 source steps did not advance after state resume')
    frames = observed['no16_later']['main_frames'] - observed['no16']['main_frames']
    syncs = observed['no16_later']['vsync'] - observed['no16']['vsync']
    if frames <= 0 or syncs <= 0:
        raise ValueError('No.16 frame counters did not advance')
    if sha(a.capture.read_bytes()) != CAPTURE or sha(a.decoded.read_bytes()) != DECODED:
        raise ValueError('capture or decoded audio identity mismatch')
    rate, pcm = wavfile.read(a.decoded)
    if rate != 44100 or pcm.dtype != np.int16 or pcm.ndim != 2 or pcm.shape[1] != 2 or len(pcm) < 50 * rate:
        raise ValueError('unexpected decoded audio')
    audio = pcm.astype(np.float64) / 32768
    windows = []
    for lo, hi in ((5, 10), (25, 30), (45, 50)):
        segment = audio[lo * rate:hi * rate]
        rms = float(np.sqrt(np.mean(segment * segment)))
        if rms <= 0:
            raise ValueError('silent capture window')
        windows.append({'seconds': [lo, hi], 'rms': round(rms, 6)})
    result = {'status': 'BOUNDED_F22_STALE_CANDIDATE_OBSERVATION', 'bound_core_sha256': CORE,
              'observed': observed, 'no16_interval': {'main_frames': frames, 'vsyncs': syncs,
                                                      'nominal_fps': round(60 * frames / syncs, 2)},
              'capture': {'mp4_sha256': CAPTURE, 'decoded_wav_sha256': DECODED, 'sample_rate': rate,
                          'samples': len(pcm), 'windows': windows},
              'limits': ['Two PC candidate runs; the first includes a state resume, not distributed F22 or Preview08.',
                         'Player state does not prove audio quality or arbitrary transition safety.',
                         'AAC capture and RMS do not determine whether the intermittent fade noise occurred.',
                         'The frame interval is one PC observation, not a matched performance comparison.',
                         'No media, audio, screenshots or state contents are exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
