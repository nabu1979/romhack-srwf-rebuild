#!/usr/bin/env python3
"""Single-offset PCM comparison; retain absolute gain and report band ratios."""
import argparse, hashlib, importlib.util, json, math
from pathlib import Path
import numpy as np

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('compare', 'ss', 'ps', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--seconds', type=float, default=10)
    p.add_argument('--ss-start', type=float, default=0)
    a = p.parse_args()
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    if sha(a.compare) != '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c':
        raise ValueError('comparison source identity mismatch')
    if not math.isfinite(a.seconds) or a.seconds <= 0:
        raise ValueError('positive finite interval required')
    if not math.isfinite(a.ss_start) or a.ss_start < 0:
        raise ValueError('nonnegative finite SS start required')
    spec = importlib.util.spec_from_file_location('compare_audio', a.compare)
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    ss, ps = c.read(a.ss), c.read(a.ps)
    n = round(a.seconds * c.FS)
    first = round(a.ss_start * c.FS)
    if len(ss) < first + n or len(ps) < n:
        raise ValueError('recording shorter than requested interval')
    ss = ss[first:first+n]
    alignment = c.compare(ss, ps)
    start = round(alignment['capture_start_seconds'] * c.FS)
    ps = ps[start:start+n]
    if len(ps) != n:
        raise ValueError('aligned interval incomplete')
    def band(x, lo, hi):
        z = np.fft.rfft(x * np.hanning(n)[:, None], axis=0)
        hz = np.fft.rfftfreq(n, 1 / c.FS)
        return float(np.sum(abs(z[(hz >= lo) & (hz < hi)]) ** 2))
    bands = []
    for lo, hi in [(0, 200), (200, 1000), (1000, 3000), (3000, 8000), (8000, 16000)]:
        ref, capture = band(ss, lo, hi), band(ps, lo, hi)
        bands.append(dict(hz=[lo, hi], ps_over_ss_db=10 * math.log10(capture / ref)
                          if ref > 0 and capture > 0 else None))
    result = dict(inputs={k: dict(sha256=sha(v), bytes=v.stat().st_size)
                          for k, v in [('compare', a.compare), ('ss', a.ss), ('ps', a.ps)]},
                  alignment=alignment, bands=bands,
                  ss_interval_seconds=[first / c.FS, (first+n) / c.FS],
                  method='Requested SS interval; global offset only; original gain; full-window Hann FFT band energy',
                  limits='Mixed PCM does not establish missing notes or identify individual instruments.')
    with a.out.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')

if __name__ == '__main__':
    main()
