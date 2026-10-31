#!/usr/bin/env python3
"""Create one private, identity-checked F22 sample experiment; never a release."""
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

import numpy as np
from scipy.signal import resample
from analyze_f_no10_sample8 import HASHES, digest, spectrum, difference
from spu_adpcm import decode_playback, encode_loop
from spu_loop_resample import resample_loop
from xa_sector import regenerated, validate_sector


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ss-archive', type=Path, required=True)
    p.add_argument('--raw-image', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--private-output-dir', type=Path, required=True)
    args = p.parse_args()
    paths = {'ss_archive': args.ss_archive, 'image': args.raw_image,
             'instruments': args.cache / 'instruments.json', 'samples': args.cache / 'samples.adpcm',
             'plans': args.cache / 'shared-plans.json'}
    for name, path in paths.items():
        if digest(path) != HASHES[name]:
            raise ValueError(f'{name} identity mismatch')
    out = args.private_output_dir.resolve()
    if out.exists() or 'private' not in out.parts:
        raise ValueError('fresh private output directory required')
    meta = next(s for s in json.loads(paths['instruments'].read_text())['samples'] if s['sample_id'] == 8)
    plan = meta['resample_plan']
    offset, bits, count, loop_start, mode = meta['source_geometry']
    if (offset, bits, count, loop_start, mode) != (60854, 8, 5606, 1791, 'forward'):
        raise ValueError('unexpected sample geometry')
    archive = paths['ss_archive'].read_bytes()
    tone = struct.unpack_from('>I', archive, 5 * 16)[0]
    pcm = np.frombuffer(archive, dtype=np.int8, count=count, offset=tone + offset).astype(float) * 256
    old = np.asarray(resample_loop(pcm.tolist(), plan))
    period, output_period, entry = (plan['original_period_frames'], plan['resampled_loop_frames'],
                                    plan['resampled_loop_start'])
    ratio = plan['ratio_numerator'] / plan['ratio_denominator']
    phase = (entry / ratio - loop_start) % period
    source_loop = pcm[loop_start:]
    frequency = np.fft.rfft(source_loop)
    frequency *= np.exp(2j * np.pi * np.arange(len(frequency)) * phase / period)
    shifted = np.fft.irfft(frequency, n=period)
    revised = old.copy()
    revised[entry:] = resample(shifted, output_period)
    if not np.isfinite(revised).all() or np.min(revised) < -32768 or np.max(revised) > 32767:
        raise ValueError('FFT resampling overflows the signed PCM range')
    encoded, info = encode_loop(np.rint(revised).astype(int).tolist(), entry, len(revised), 400000)
    blob = paths['samples'].read_bytes()
    original = blob[meta['bank_offset']:meta['bank_offset'] + meta['adpcm_size']]
    if len(encoded) != len(original) or info['loop_entry_filter'] != 0:
        raise ValueError('changed sample length or loop history policy')
    decoded = decode_playback(encoded, len(revised) + 2 * output_period)
    if decoded[entry:entry + output_period] != decoded[entry + output_period:entry + 2 * output_period]:
        raise ValueError('decoded loop differs on second traversal')
    # Fixed position verified inside archive entry 5. Refuse if any byte differs.
    lba, first_offset = 1892, 184
    original_sectors = []
    with args.raw_image.open('rb') as source:
        for i in range(2):
            source.seek((lba + i) * 2352)
            sector = source.read(2352)
            validate_sector(sector, lba + i)
            original_sectors.append(sector)
    payload = bytearray().join(s[24:2072] for s in original_sectors)
    if payload[first_offset:first_offset + len(original)] != original:
        raise ValueError('candidate image sample preimage mismatch')
    payload[first_offset:first_offset + len(encoded)] = encoded
    changed = []
    for i, original_sector in enumerate(original_sectors):
        s = bytearray(original_sector)
        s[24:2072] = payload[i * 2048:(i + 1) * 2048]
        s = regenerated(s)
        validate_sector(s, lba + i)
        changed.append(s)
    out.mkdir(parents=True)
    image = out / 'NO10_SAMPLE8_EXPERIMENT.bin'
    shutil.copyfile(args.raw_image, image)
    with image.open('r+b') as stream:
        for i, sector in enumerate(changed):
            stream.seek((lba + i) * 2352)
            stream.write(sector)
    cue = out / 'NO10_SAMPLE8_EXPERIMENT.cue'
    # Preserve the original profile's track/index geometry, changing its filename only.
    source_cue = args.raw_image.with_suffix('.cue')
    cue_text = source_cue.read_text()
    if args.raw_image.name not in cue_text:
        raise ValueError('source cue does not name expected raw image')
    cue.write_text(cue_text.replace(args.raw_image.name, image.name))
    source_psd = spectrum(source_loop)
    report = {'status': 'PRIVATE_SINGLE_SAMPLE_EXPERIMENT_NOT_A_FIX',
              'image_sha256': digest(image), 'encoded_sample_sha256': hashlib.sha256(encoded).hexdigest(),
              'modified_lbas': [lba, lba + 1], 'sample_bytes': len(encoded),
              'source_to_old_loop_db': difference(source_psd, spectrum(old[entry:])),
              'source_to_new_loop_db': difference(source_psd, spectrum(revised[entry:])),
              'source_to_new_decoded_loop_db': difference(source_psd, spectrum(np.asarray(decoded[entry:entry + output_period]))),
              'limits': ['Only one sample was changed; no whole-song or subjective benefit is established.',
                         'Attack remains linear while the loop uses periodic Fourier resampling; the join may change.',
                         'State, media and encoded sample remain private. Do not distribute this diagnostic.']}
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
