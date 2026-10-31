#!/usr/bin/env python3
"""Check three private F41 playback states and shift-only reference comparisons."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from inspect_f38_stale_candidate import fields

CORE = '94cc9c2e406d7ade124ca2f2b6a54820362c4d9e4d4b3d5fd46c657df9472f0a'
COMPARE = '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
CASES = {
    20: {'record': 16, 'state': 'cbf6fe679cdb4f3b90e0dff63a728d0795c110bf845b9ffc4bbcb678f40b8eb0',
         'mp4': '85e68b557edf139f55aa7b4874058081f073326d2de331b372c7cca58afdeced',
         'wav': '7f3ba73990d57859e38841b8bd8eb0d5da33f0ccd79f79703e4161f4be4bef92',
         'reference': '3c2b1a5baff8546f16c596331bd8d4aa30e31b64ee8f88d5f6505e69353d15ac'},
    27: {'record': 21, 'state': 'efca6ac7d89e34013810598df81c745ce3e23c257e2bb84eb07ccdb1d0ccd3b9',
         'mp4': '79d0a6e920f6bcbd611d43e5e446c631f40f7cd452f715efefc365f421ae1876',
         'wav': '22951d2a394ed6b362bef4105c10ce1009e0637cbff99feaf3a9da6ef1c2c861',
         'reference': '4e37df9e49e97d34833ea91bc31e137b4f25c88f5f78f37cc538d078b0fb4d73'},
    39: {'record': 38, 'state': 'c3a32a51ea763a3f23c7bd4b9ecb90965bf3dfabf4066ae3d205d55820371449',
         'mp4': '3e2ee4ad140b3c051713595e0709f5f27794f333684e1d72e6f21d074d866e75',
         'wav': '9dcd1e4e04d2eec9510ed53c23f5641db5b0c0074bc0bfae23f35fc90c830943',
         'reference': 'a0248db75445dc5245e3db1def0e7ac14ccd7c0dfa2f88df8c691e3222925210'},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'compare_source', 'private_reference_dir', 'capture_dir', 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = p.parse_args()
    if a.out.exists() or sha(a.core) != CORE or sha(a.compare_source) != COMPARE:
        raise ValueError('core, comparison source, or output mismatch')
    spec = importlib.util.spec_from_file_location('private_audio_comparison', a.compare_source)
    compare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compare)
    core = a.core.read_bytes()
    references, captures, observed = {}, {}, {}
    for number, case in CASES.items():
        state = a.capture_dir / f'short41-record-route-{(20, 27, 39).index(number)}.private.sav'
        mp4 = a.capture_dir / f'short41-record-{number}.private.mp4'
        wav = a.capture_dir / f'short41-record-{number}.private.wav'
        reference = a.private_reference_dir / f'record{case["record"]}-candidate-reference' / f'ss-record{case["record"]}.wav'
        for path, key in ((state, 'state'), (mp4, 'mp4'), (wav, 'wav'), (reference, 'reference')):
            if sha(path) != case[key]:
                raise ValueError(f'identity mismatch: {number} {key}')
        player = fields(state.read_bytes(), core, f41=True)
        if (player['record'], player['bound'], player['fault'], player['trial_fault'], player['custom_active']) != (case['record'], 1, 0, 0, 1):
            raise ValueError(f'player mismatch: {number}')
        observed[number] = player
        captures[number] = compare.read(wav)
        references[case['record']] = compare.read(reference)[:8 * 44100]
    result = {}
    for number, capture in captures.items():
        candidates = {}
        for record, reference in references.items():
            comparison = compare.compare(reference, capture)
            candidates[record] = {key: round(comparison[key], 4) for key in (
                'capture_start_seconds', 'shift_only_log_envelope_correlation',
                'shift_only_chroma_cosine', 'alignment_objective')}
        selected = CASES[number]['record']
        if max(candidates, key=lambda x: candidates[x]['alignment_objective']) != selected:
            raise ValueError(f'selected reference was not highest of three: {number}')
        result[number] = {'player': observed[number], 'comparisons': candidates}
    report = {'status': 'BOUNDED_F41_ADDED_SONG_PLAYBACK_NOT_ACCEPTANCE', 'bound_core_sha256': CORE,
              'observations': result,
              'limits': ['One PC trial per song; no full transition or game acceptance.',
                         'Three-way comparison confirms playback of the selected SS material only.',
                         'It does not establish that the selected SS registration matches the original PS song.',
                         'AAC, mix and isolated reference confound fidelity and missing-note judgments.',
                         'No media, recordings, save states or RAM are exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
