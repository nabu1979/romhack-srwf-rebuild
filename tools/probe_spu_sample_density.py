#!/usr/bin/env python3
"""Isolated real-sample ADPCM/Gaussian experiment, not a full-song renderer.

Input Gaussian coefficients are extracted from DuckStation src/core/spu.cpp.
All source PCM and encoded variants stay in the private input workspace;
the output JSON contains only hashes, geometry and spectral measurements.
"""
import argparse, hashlib, json, math, struct
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy.signal import welch
from spu_loop_resample import resample_loop, corrected_pitch
from spu_adpcm import encode_loop, decode_playback

def scaled_plan(plan, factor, budget):
    if factor not in (1, 2, 4):
        raise ValueError('explicit density factor 1, 2 or 4 required')
    p = dict(plan)
    ratio = Fraction(p['ratio_numerator'] * factor, p['ratio_denominator'])
    p.update(ratio_numerator=ratio.numerator, ratio_denominator=ratio.denominator,
             pitch_compensation_ratio=float(ratio), resampling_required=ratio != 1)
    for key in ('resampled_loop_start', 'resampled_loop_frames', 'total_frames', 'adpcm_bytes'):
        p[key] *= factor
    if p['adpcm_bytes'] > budget:
        raise ValueError('explicit sample budget exceeded')
    return p

def render(pcm, pitch, gaussian):
    pos = np.arange(44100, dtype=np.int64) * pitch
    i, f = pos >> 12, (pos >> 4) & 255
    if gaussian is not None:
        g = gaussian
        terms = [pcm[(i-3) % len(pcm)] * g[255-f], pcm[(i-2) % len(pcm)] * g[511-f],
                 pcm[(i-1) % len(pcm)] * g[256+f], pcm[i % len(pcm)] * g[f]]
        return (sum(t >> 14 for t in terms) >> 1).astype(float)
    return (pcm[i % len(pcm)] * (4096-(pos & 4095)) +
            pcm[(i+1) % len(pcm)] * (pos & 4095)) / 4096.

def energies(y):
    hz, power = welch(y, 44100, nperseg=8192)
    return [float(power[(hz >= lo) & (hz < hi)].sum())
            for lo, hi in [(200, 1000), (1000, 3000), (3000, 8000), (8000, 16000)]]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('bgm', 'instruments', 'adpcm', 'gaussian', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--record', type=int, required=True)
    p.add_argument('--sample', type=int, required=True)
    p.add_argument('--keys', type=int, nargs='+', required=True)
    p.add_argument('--sample-budget', type=int, default=40000)
    a = p.parse_args()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    raw = a.bgm.read_bytes()
    if sha(raw) != '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':
        raise ValueError('source revision mismatch')
    if not 0 <= a.record < 65 or any(not 0 <= k <= 127 for k in a.keys):
        raise ValueError('record/key range')
    g = np.array(json.loads(a.gaussian.read_text()), dtype=np.int64)
    if g.shape != (512,) or np.any(abs(g) > 32768):
        raise ValueError('Gaussian coefficient shape/range')
    meta = json.loads(a.instruments.read_text())
    sample = meta['samples'][a.sample]
    regions = [r for ins in meta['instruments'] for r in ins['regions']
               if r.get('sample_id') == a.sample]
    if len({(r['unity_key'], r['fine_tune_cents']) for r in regions}) != 1:
        raise ValueError('sample has multiple tuning regions; select explicitly')
    region = regions[0]
    offset, bits, frames, loop, mode = sample['source_geometry']
    if mode != 'forward' or bits not in (8, 16):
        raise ValueError('only forward PCM8/16 loops supported')
    tone, tone_end = struct.unpack_from('>2I', raw, a.record * 16)
    if offset < 0 or tone + offset + frames * bits // 8 > tone_end:
        raise ValueError('source geometry outside tone bank')
    pcm = np.frombuffer(raw, dtype='i1' if bits == 8 else '>i2', count=frames,
                        offset=tone+offset).astype(np.int64)
    if bits == 8:
        pcm *= 256
    source = pcm[loop:]
    blob = a.adpcm.read_bytes()
    baseline = blob[sample['bank_offset']:sample['bank_offset']+sample['adpcm_size']]
    if sha(baseline) != sample['sha256']:
        raise ValueError('sample hash mismatch')
    rows = []
    for factor in (1, 2, 4):
        plan = scaled_plan(sample['resample_plan'], factor, a.sample_budget)
        if factor == 1:
            encoded = baseline
        else:
            target = [round(x) for x in resample_loop(pcm.tolist(), plan)]
            encoded, _ = encode_loop(target, plan['resampled_loop_start'], len(target), a.sample_budget)
        start, length = plan['resampled_loop_start'], plan['resampled_loop_frames']
        decoded = decode_playback(encoded, start + 3 * length)
        if decoded[start:start+length] != decoded[start+length:start+2*length] or decoded[start:start+length] != decoded[start+2*length:]:
            raise ValueError('decoder history loop mismatch')
        wave = np.array(decoded[start:start+length], dtype=np.int64)
        for key in a.keys:
            row = dict(factor=factor, key=key, adpcm_bytes=len(encoded), adpcm_sha256=sha(encoded))
            try:
                pitch = corrected_pitch(plan, key, region['unity_key'], region['fine_tune_cents'])['register']
                if pitch > 16383:
                    raise ValueError('SPU pitch overflow')
            except ValueError as e:
                rows.append(dict(row, rejected=str(e)))
                continue
            nominal = 2 ** ((key-region['unity_key']+region['fine_tune_cents']/100)/12)
            ref = energies(render(source, round(nominal*4096), None))
            test = energies(render(wave, pitch, g))
            row.update(pitch=pitch, band_db_vs_source_linear=[10*math.log10(y/x)
                       if x > 0 and y > 0 else None for x, y in zip(ref, test)])
            rows.append(row)
    report = dict(status='ISOLATED_LOOP_EXPERIMENT_NOT_GAME_FIDELITY', record=a.record,
                  sample=a.sample, inputs={k: dict(sha256=sha(v.read_bytes()), bytes=v.stat().st_size)
                  for k, v in [('bgm', a.bgm), ('instruments', a.instruments), ('adpcm', a.adpcm), ('gaussian', a.gaussian)]},
                  bands_hz=[[200,1000],[1000,3000],[3000,8000],[8000,16000]], results=rows,
                  limits=['One-second periodic sustain; no attack, ADSR, effects or mixing.',
                          'Constant key only; full bend/LFO pitch limits need separate proof.',
                          'Reference uses linear interpolation and quantized constant pitch, not complete SCSP emulation.',
                          'Whole-bank budget and runtime pitch sidecar must be updated before any game integration.'])
    with a.out.open('x') as f:
        json.dump(report, f, indent=2)
        f.write('\n')

if __name__ == '__main__':
    main()
