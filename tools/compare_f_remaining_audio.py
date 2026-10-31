#!/usr/bin/env python3
"""Compare identified native PS captures with a bounded set of SS references."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from inspect_f38_stale_candidate import fields

CORE = '94cc9c2e406d7ade124ca2f2b6a54820362c4d9e4d4b3d5fd46c657df9472f0a'
COMPARE = '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
REFERENCES = {
    0: 'a4dd2857ac17a230d32845e05b15de350febf456fe700ada402c7a5be86782a3',
    1: 'e4703f6eceafd821a1dc177317e538c893ee8f8dd9e13c4520f593db3d8447cb',
    2: '42752030365c2e671db91c386c5ba17dc60ceea376b797df40f125bf562635cf',
    3: 'a19eafc099cac70709ae66fe48647a869a0dca6478d57deafdb120932c68c495',
    24: '5b94aa2a1df8d29a9bc94ff782739cb90906b8d7fa84b7e7b3051e734206fee0',
    27: 'cc5c1dd82434f8ba528d370d4a6208b25f0aa70fd6305f2ecc776f967ba9ba77',
    43: 'c700ca2a5a829d241ed161283fd300cca3763f1ebc9c33e9661291ffe9d0f6a8',
    46: '93360d732b1d2fbb8b896bf810409be96e38a927f1784a31e2fef53256871185',
    58: '559d66bb664fdeec321bc8df92d5d02d5115b1b18c197c57b478ab200ec92a12',
    62: '842434f32b2ea4e166b6f3e4447b57a28988b28b96874cbcc409ff8a3cf43d56',
}
# Value order: PS archive, state, captured MP4, decoded PCM WAV.
CASES = {
    5: (0, '12f64d3b541005c76b1392405233dab592a568e8522b52f069a68af310608ddc', 'd53341b3ba86c589234812fef2f9fc405354a9f4980d03c3dd196fd1673b1e64', 'd3a53ac0bf159931e1c99588d0e92f553fd05279e5d7f32b012f025b8d781548'),
    6: (1, 'd7e954cd5dfd13c984b56ff288be849bfc88bed5475c97861f34dce5b5ff3982', '02457afff4400faa73d143965101c232b9fce7c3471a077cf850b62c46147cec', '4dcc190ad9025b51f0c84d0dc564438447778dccc96f741b162b0dfc2eb8a75b'),
    7: (2, 'b997538890a23d2e4d975aa77d56daf1591a2a8989d484143685488d7ab25472', 'ad293596d4617823add8b31ee9c041e8241e2d87189fb50b7f33f746bb944867', 'dc7a13f3088d0a06ef6e944606902d482c9da2e9ad9124370f8a0680ab2cff2c'),
    30: (24, '308f3ac266eff51deb7b8b834f949370bac68b3d6624cf6600c991815f54ec37', '9af2e42fec87a387a315fabfccac5c504f1e5b6ce040db35183cfb43c7c370d1', '9b24586ea81002de1c46181641ef6ed2b0ad661810816e9af46f0eb154dc9fab'),
    35: (27, 'da7aee99bb3f15c8ed346d754140d3b87bb3a933f922bce13ddf708424361918', 'c69410e4efcacddcd2c6bf1009d7ee21db35296548ec06f4c094a23957ebc6e5', '3c3d4567768576d0e237a92a9b0725269cf9e566d58111567fb698a38456f5ac'),
    45: (39, '93a6577b363c868e42031b67c22b92c2e098bef97b94024755a3ce7955f9298b', '01e09be1ce3a27a19123bcb364ea7fae5705792bb708ffbbefcfe96c4abf945b', '7d4747af82ae5dbadedb8dce97c3353fbdc918374acaa3dcdd77fe12fc1e707e'),
    49: (42, '0ae3c9997fec5908a969d812e92426572768886eefbe84215e3a24349a9e3bce', '7fe053e7a7fb90836b6d9c05769adff4369ab9a0dc6c3cb20766ee68a05aaf0f', '3f019308b8a46a175177a33b1435704d0d2ddd7de1e5680a336a08bfd65420f6'),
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
    refs = {}
    for record, expected in REFERENCES.items():
        path = a.private_reference_dir / f'record{record}-candidate-reference' / f'ss-record{record}.wav'
        if sha(path) != expected:
            raise ValueError(f'SS reference identity mismatch: {record}')
        refs[record] = compare.read(path)[:8 * 44100]
    core, rows = a.core.read_bytes(), {}
    for index, (number, (archive, state_hash, mp4_hash, wav_hash)) in enumerate(CASES.items()):
        prefix = 'native49' if number == 49 else 'remaining-native'
        state = a.capture_dir / (f'{prefix}-route-0.private.sav' if number == 49 else f'{prefix}-route-{index}.private.sav')
        mp4, wav = (a.capture_dir / f'{prefix}-{number}.private.{ext}' for ext in ('mp4', 'wav'))
        for path, expected in ((state, state_hash), (mp4, mp4_hash), (wav, wav_hash)):
            if sha(path) != expected:
                raise ValueError(f'capture identity mismatch: {number}')
        player = fields(state.read_bytes(), core, f41=True)
        if (player['bound'], player['fault'], player['trial_fault'], player['custom_active']) != (0, 0, 0, 0):
            raise ValueError(f'not the native music path: {number}')
        capture = compare.read(wav)
        comparisons = {}
        for record, reference in refs.items():
            result = compare.compare(reference, capture)
            comparisons[record] = {key: round(result[key], 4) for key in (
                'capture_start_seconds', 'shift_only_log_envelope_correlation',
                'shift_only_chroma_cosine', 'alignment_objective')}
        rows[number] = {'ps_archive': archive, 'player': player, 'comparisons': comparisons}
    if max(rows[49]['comparisons'], key=lambda k: rows[49]['comparisons'][k]['alignment_objective']) != 46:
        raise ValueError('No.49 selected reference is not the best of this bounded set')
    result = {'status': 'BOUNDED_PS_SS_COMPARISON_NOT_IDENTITY_ACCEPTANCE', 'core_sha256': CORE,
              'observations': rows,
              'limits': ['Only ten SS references, not a search of all 65 registrations.',
                         'Eight-second reference, one capture per PS track and shift-only alignment.',
                         'PS loading, fades, AAC and arrangement differences can confound the rankings.',
                         'The PC captures do not prove Android behavior, mapping or audio quality.',
                         'No media, recordings, save states or RAM are exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
