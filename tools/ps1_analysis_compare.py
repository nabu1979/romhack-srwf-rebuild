"""Triage cross-platform melodic fragments; never identify song names.

CLI requires --layout paired (PS1 F) or boundaries (F final). Eight-note
pitch-class fragments discard rhythm/timbre and can collide. The reported
10-shared/2x-runner threshold is an uncalibrated triage heuristic, not confidence
in identity. Input files remain read-only; output contains counts/indices only.
"""
import argparse
import collections
import json
import struct
from pathlib import Path
from ps1_analysis_seq import parse


def grams(notes):
    channels = collections.defaultdict(list)
    for ch, key in notes:
        channels[ch].append(key)
    return {tuple((k - ns[i]) % 12 for k in ns[i:i + 8])
            for ns in channels.values() for i in range(len(ns) - 7)
            if len(set(ns[i:i + 8])) >= 4}


def extents(data, layout):
    """Decode explicit layout and reject malformed offsets before SEQ parsing."""
    if layout not in ('paired', 'boundaries'):
        raise ValueError('layout must explicitly be paired or boundaries')
    if len(data) < 4:
        raise ValueError('truncated table')
    size = struct.unpack_from('<I', data)[0]
    if size < 8 or size % (8 if layout == 'paired' else 4) or size > len(data):
        raise ValueError('invalid table size for selected layout')
    pointers = [off + struct.unpack_from('<I', data, off)[0]
                for off in range(0, size, 4)]
    if any(p < size or p > len(data) for p in pointers):
        raise ValueError('table pointer outside archive')
    if any(a > b for a, b in zip(pointers, pointers[1:])):
        raise ValueError('table pointers out of order')
    ranges = (list(zip(pointers[::2], pointers[1::2])) if layout == 'paired'
              else list(zip(pointers, pointers[1:])))
    return size, ranges


def compare(archive, ss_metadata, *, layout):
    data = Path(archive).read_bytes()
    ss = json.loads(Path(ss_metadata).read_text())['records']
    ss_grams = [grams([(n['channel'], n['key']) for n in r['notes']]) for r in ss]
    table_size, ranges = extents(data, layout)
    results, empty, qualified = [], [], []
    for index, (start, end) in enumerate(ranges):
        if end - start < 16:
            empty.append(index)
            continue
        vh = start + struct.unpack_from('<I', data, start)[0]
        if not start + 8 <= vh <= end or data[vh:vh + 4] != b'pBAV':
            raise ValueError(f'entry {index}: invalid SEQ/VH bounds or signature')
        parsed = parse(data[start + 8:vh])
        notes = [(e['status'] & 15, e['data'][0]) for e in parsed['events']
                 if e.get('status', 0) >> 4 == 9 and e['data'][1]]
        g = grams(notes)
        scores = sorted(((len(g & x), i) for i, x in enumerate(ss_grams)),
                        key=lambda x: (-x[0], x[1]))
        top = scores[0][0] if scores else 0
        runner = scores[1][0] if len(scores) > 1 else 0
        passes = top >= 10 and top >= 2 * max(1, runner)
        if passes:
            qualified.append(scores[0][1])
        results.append({
            'ps_archive_index': index, 'note_on_count': len(notes),
            'fragments': len(g), 'top_tied_count': sum(n == top for n, _ in scores),
            'triage_threshold_pass': passes, 'identity_verified': False,
            'ss_candidates': [{'index': i, 'matched_fragments': n,
                               'ss_fragments': len(ss_grams[i])}
                              for n, i in scores[:5]],
        })
    return {
        'schema': 2, 'layout': layout,
        'warning': 'Fragment similarity is candidate triage only; no title, cue mapping, identity, or playback validation.',
        'heuristic': {'minimum_shared_fragments': 10, 'minimum_runner_ratio': 2,
                      'calibrated_identity_confidence': False},
        'counts': {'table_bytes': table_size, 'table_pointers': table_size // 4,
                   'archive_intervals': len(ranges), 'empty_intervals': len(empty),
                   'parsed_sequences': len(results), 'ss_records': len(ss),
                   'triage_pass_entries': len(qualified),
                   'triage_pass_unique_ss_records': len(set(qualified))},
        'empty_indices': empty, 'results': results,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('ss_metadata')
    parser.add_argument('--layout', choices=('paired', 'boundaries'), required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    report = compare(args.archive, args.ss_metadata, layout=args.layout)
    Path(args.out).write_text(json.dumps(report, indent=2) + '\n')
