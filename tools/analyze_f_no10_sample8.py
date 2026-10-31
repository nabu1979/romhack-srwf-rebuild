#!/usr/bin/env python3
"""Bounded No.10 sample conversion spectrum, not a playback-quality test."""
import argparse
import collections
import hashlib
import json
import mmap
import struct
from pathlib import Path

import numpy as np
from scipy import signal
from spu_adpcm import decode_block
from spu_loop_resample import resample_loop

HASHES = {
    'ss_archive': '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131',
    'image': '14c38dbe03539b4e021ce65589ad4b75c2702f7de60fd939f315a635c8d76051',
    'instruments': '08574e99a336cfa1c47e5b19a0d407780dd9cbf5a7fe658909fbf303a4c8aaab',
    'samples': '43bfbcc500e49716b6af3b4bb0b24251c88acc53bf4ae4ebb8c211b8bf0ff551',
    'plans': '78d545545d9cee81983e3cb44352c632650c9955fb5906634b507a89985e1fd7',
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def image_has_sample(path, sample):
    """Verify the complete sample across Mode-2 user-data sector boundaries."""
    with path.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as image:
        start = 0
        while True:
            match = image.find(sample[:512], start)
            if match < 0:
                return False
            start = match + 1
            sector, raw_offset = divmod(match, 2352)
            off = raw_offset - 24
            if not 0 <= off < 2048:
                continue
            reconstructed = bytearray()
            while len(reconstructed) < len(sample) + off:
                pos = sector * 2352
                if pos + 2352 > len(image) or image[pos + 15] != 2:
                    break
                reconstructed.extend(image[pos + 24:pos + 2072])
                sector += 1
            if reconstructed[off:off + len(sample)] == sample:
                return True


def spectrum(data):
    frequency, power = signal.welch(data, fs=44100, nperseg=min(512, len(data)), scaling='spectrum')
    return [float(np.sum(power[(frequency >= low) & (frequency < high)]))
            for low, high in ((200, 1000), (1000, 3000), (3000, 8000), (8000, 16000))]


def difference(left, right):
    return [round(float(10 * np.log10(max(b, 1e-25) / max(a, 1e-25))), 2)
            for a, b in zip(left, right)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ss-archive', type=Path, required=True)
    p.add_argument('--raw-image', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    paths = {'ss_archive': args.ss_archive, 'image': args.raw_image,
             'instruments': args.cache / 'instruments.json', 'samples': args.cache / 'samples.adpcm',
             'plans': args.cache / 'shared-plans.json'}
    for name, path in paths.items():
        if digest(path) != HASHES[name]:
            raise ValueError(f'{name} identity mismatch')
    samples = json.loads(paths['instruments'].read_text())['samples']
    meta = next(s for s in samples if s['sample_id'] == 8)
    blob = paths['samples'].read_bytes()
    encoded = blob[meta['bank_offset']:meta['bank_offset'] + meta['adpcm_size']]
    if len(encoded) < 512 or not image_has_sample(args.raw_image, encoded):
        raise ValueError('complete sample not found in verified F22 image')
    archive = paths['ss_archive'].read_bytes()
    tone = struct.unpack_from('>I', archive, 5 * 16)[0]
    offset, bits, count, loop_start, mode = meta['source_geometry']
    if bits != 8 or mode != 'forward':
        raise ValueError('unexpected sample geometry')
    original = np.frombuffer(archive, dtype=np.int8, count=count, offset=tone + offset).astype(float) * 256
    target = np.asarray(resample_loop(original.tolist(), meta['resample_plan']))
    decoded, history = [], (0, 0)
    for pos in range(0, len(encoded), 16):
        block, history = decode_block(encoded[pos:pos + 16], history)
        decoded.extend(block)
    decoded = np.asarray(decoded[:len(target)], dtype=float)
    loop_target = meta['resample_plan']['resampled_loop_start']
    original_psd, target_psd, decoded_psd = map(spectrum,
        (original[loop_start:], target[loop_target:], decoded[loop_target:]))
    notes = json.loads(paths['plans'].read_text())['first']['notes']
    selected = [n for n in notes if n['sample_id'] == 8]
    if len(selected) != 400:
        raise ValueError('unexpected first-pass note count')
    result = {'status': 'BOUNDED_SAMPLE_SPECTRUM_NOT_PLAYBACK', 'sample_id': 8,
              'sample_identical_in_f22_raw_image': True,
              'sample_sha256': hashlib.sha256(encoded).hexdigest(),
              'first_pass_planned_events': len(selected),
              'planned_keys': [min(n['key'] for n in selected), max(n['key'] for n in selected)],
              'planned_channels': sorted({n['channel'] for n in selected}),
              'bands_hz': [[200, 1000], [1000, 3000], [3000, 8000], [8000, 16000]],
              'source_to_resampled_db': difference(original_psd, target_psd),
              'resampled_to_adpcm_db': difference(target_psd, decoded_psd),
              'source_to_adpcm_db': difference(original_psd, decoded_psd),
              'limits': ['Loop-only spectra at an assumed 44.1 kHz source clock; actual pitch varies by note.',
                         'Welch band powers are not whole-song voice balance or a measure of perceived quality.',
                         'Does not model SPU interpolation, envelopes, reverb, voice stealing or the source mixer.',
                         'Planned source note counts are not proof of actual played or audible notes.',
                         'No raw sample, game media or audio is exported.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
