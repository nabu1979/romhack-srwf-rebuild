#!/usr/bin/env python3
"""Verify the private F42 No.49 playback observation and its audio reference."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from inspect_f38_stale_candidate import fields

EXPECTED = {
    'core': '3eb123e9f7b8c35c8225e4b32a790a770656494a46f1340a1325b2b7a65fdbad',
    'state': 'cb7c9476f7f880a1195a253cdaf17dcdc4faa547fbe0c2c6e057342af04c5bb7',
    'capture': '65c4906b8be332aa5b18e53126a23f249a9ac9822e048ff4f42656beb281d255',
    'wav': 'bf33640cca1aaa7c73d5bfcc86c96c572747a9df6a302846cb4c79f9976eeadc',
    'reference': '93360d732b1d2fbb8b896bf810409be96e38a927f1784a31e2fef53256871185',
    'compare_source': '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*EXPECTED, 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError('output already exists')
    for name, expected in EXPECTED.items():
        if hashlib.sha256(getattr(a, name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'identity mismatch: {name}')
    player = fields(a.state.read_bytes(), a.core.read_bytes(), f42=True)
    if (player['record'], player['bound'], player['fault'], player['trial_fault'], player['custom_active']) != (46, 1, 0, 0, 1):
        raise ValueError('unexpected No.49 player state')
    spec = importlib.util.spec_from_file_location('private_audio_comparison', a.compare_source)
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    reference = compare.read(a.reference)[:8 * 44100]
    comparison = compare.compare(reference, compare.read(a.wav))
    result = {'status': 'BOUNDED_F42_NO49_PLAYBACK_NOT_ACCEPTANCE', 'player': player,
              'alignment': {key: round(comparison[key], 4) for key in (
                  'capture_start_seconds', 'shift_only_log_envelope_correlation',
                  'shift_only_chroma_cosine', 'alignment_objective')},
              'input_sha256': EXPECTED,
              'limits': ['One PC Sound Test run; no Android, full-song or transition acceptance.',
                         'AAC mix and isolated SS reference do not establish absence of missing notes.',
                         'SS46 bus4-to-EON is an explicit experimental effect policy.',
                         'No media, recordings, state or RAM are exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
