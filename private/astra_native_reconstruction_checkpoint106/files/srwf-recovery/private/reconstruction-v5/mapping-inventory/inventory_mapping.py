#!/usr/bin/env python3
"""Read-only F-only catalog correspondence research; never adopt cue mappings.

Original assets are read privately. Outputs contain identifiers, hashes and counts,
not score events, audio or assets. All similarity rules are uncalibrated triage.
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics
import struct
import sys

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[2]
COMMIT = '11aa48f1be83cddcd5585bd24e0b612d1bf746a1'
PS_SHA = '300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb'
SS_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def features(notes, length=6, normalized_rhythm=False):
    """Set of channel-local, transposition-invariant fragments; no index prior.

    Preserve event order within channel, including simultaneous notes. Retain all
    channels: this custom-bank data does not establish a universal drum channel.
    Rhythm is inter-onset spacing / median positive spacing, quantized to eighths.
    Python's round-to-even is deliberately part of this reproducible heuristic.
    """
    channels = collections.defaultdict(list)
    for note in notes:
        channels[note['channel']].append(note)
    result = set()
    for notes_in_channel in channels.values():
        for i in range(len(notes_in_channel) - length + 1):
            window = notes_in_channel[i:i + length]
            keys = [note['key'] for note in window]
            if len({key % 12 for key in keys}) < 3:
                continue
            pitch = tuple((key - keys[0]) % 12 for key in keys)
            if not normalized_rhythm:
                result.add(pitch)
                continue
            deltas = [b['tick'] - a['tick'] for a, b in zip(window, window[1:])]
            if any(delta < 0 for delta in deltas):
                raise ValueError('nonmonotonic channel note timestamps')
            positive = [delta for delta in deltas if delta > 0]
            if not positive:
                continue
            median = statistics.median(positive)
            result.add((pitch, tuple(round(delta / median * 8) for delta in deltas)))
    return result


def rank_features(query, catalog):
    """Return ties explicitly; ascending index is display order, not a decision."""
    frequency = collections.Counter(f for group in catalog.values() for f in group)
    idf = {f: math.log((len(catalog) + 1) / (count + 1)) + 1
           for f, count in frequency.items()}
    scores = []
    for index, group in catalog.items():
        shared = query & group
        score = math.fsum(idf[f] for f in sorted(shared))
        scores.append({'ss_index': index, 'shared_fragments': len(shared),
                       'score': score, 'source_fragments': len(group)})
    scores.sort(key=lambda row: (-row['score'], row['ss_index']))
    if not scores or scores[0]['score'] == 0:
        return {'query_fragments': len(query), 'best_indices': [],
                'best_score': 0.0, 'best_shared_fragments': 0,
                'runner_ratio': None, 'qualified_unique': False, 'candidates': []}
    best = scores[0]
    ties = [row['ss_index'] for row in scores
            if math.isclose(row['score'], best['score'], rel_tol=0, abs_tol=1e-9)]
    runner = scores[1]['score'] if len(scores) > 1 else 0
    ratio = best['score'] / runner if runner > 0 else None
    qualified = len(ties) == 1 and best['shared_fragments'] >= 10 and (
        runner == 0 or best['score'] >= 2 * runner)
    # Keep every boundary tie rather than silently truncate equal candidates.
    boundary = scores[min(4, len(scores) - 1)]['score']
    displayed = [row for row in scores if row['score'] > 0 and (
        row['score'] > boundary or math.isclose(row['score'], boundary, rel_tol=0, abs_tol=1e-9))]
    return {'query_fragments': len(query), 'best_indices': ties,
            'best_score': best['score'], 'best_shared_fragments': best['shared_fragments'],
            'runner_ratio': ratio, 'qualified_unique': qualified, 'candidates': displayed}


def verified_module(relative, local, tree):
    raw = local.read_bytes()
    expected = tree[relative]['sha']
    actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if actual != expected:
        raise ValueError(f'{relative}: pinned Git blob mismatch')
    spec = importlib.util.spec_from_file_location(local.stem, local)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, {'repo_path': relative, 'git_blob': actual, 'sha256': digest(raw)}


def duplicates(rows, field):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[row[field]].append(row['ss_index'])
    return sorted(group for group in groups.values() if len(group) > 1)


def classify(legacy, pitch, rhythm, duplicate_sets):
    best = set(pitch['best_indices'])
    if len(best) > 1 and any(best == set(group) for group in duplicate_sets):
        if best == set(rhythm['best_indices']):
            return 'exact_payload_duplicate_ambiguity'
    if pitch['qualified_unique'] and rhythm['qualified_unique'] and (
            pitch['best_indices'] == rhythm['best_indices']):
        return 'multi_feature_candidate'
    if legacy['triage_threshold_pass']:
        return 'legacy_threshold_only_candidate'
    if pitch['query_fragments'] == 0 and rhythm['query_fragments'] == 0:
        return 'insufficient_fragments'
    return 'weak_or_conflicting'


def make_report(ps_path, ss_path):
    tree_doc = json.loads((RECOVERY / 'remote-tree.json').read_text())
    if tree_doc['sha'] != COMMIT:
        raise ValueError('wrong source tree commit')
    tree = {entry['path']: entry for entry in tree_doc['tree']}
    sys.path.insert(0, str(HERE / 'reference/tools'))
    seq, p1 = verified_module('tools/ps1_analysis_seq.py', HERE / 'reference/tools/ps1_analysis_seq.py', tree)
    comparator, p2 = verified_module('tools/ps1_analysis_compare.py', HERE / 'reference/tools/ps1_analysis_compare.py', tree)
    ss_seq, p3 = verified_module('tools/ss_analysis_sequences.py', RECOVERY / 'repo/tools/ss_analysis_sequences.py', tree)
    ss_seq.selftest()
    ps_bytes, ss_bytes = ps_path.read_bytes(), ss_path.read_bytes()
    if digest(ps_bytes) != PS_SHA or digest(ss_bytes) != SS_SHA:
        raise ValueError('original BGM hash mismatch')
    registrations, ss_records = [], []
    count = struct.unpack_from('>I', ss_bytes)[0] // 16
    if count != 65:
        raise ValueError('unexpected SS registration count')
    for index in range(count):
        tone, sequence, dsp, end = struct.unpack_from('>4I', ss_bytes, index * 16)
        if not count * 16 <= tone < sequence < dsp < end <= len(ss_bytes):
            raise ValueError('invalid SS registration bounds')
        bank_count, pointer = struct.unpack_from('>HI', ss_bytes, sequence)
        base = sequence + pointer
        ppqn, tempo_count, normal, loop = struct.unpack_from('>4H', ss_bytes, base)
        if bank_count != 1 or normal != 8 + tempo_count * 8:
            raise ValueError('unhandled SS sequence layout')
        parsed = ss_seq.parse_stream(ss_bytes, base + normal, dsp)
        if parsed['status'] not in ('validated_first_loop', 'validated_end'):
            raise ValueError(f'SS {index} unsupported: {parsed.get("error")}')
        parsed.update(archive_record_index=index, ppqn=ppqn)
        ss_records.append(parsed)
        registrations.append({
            'ss_index': index, 'title': None, 'sequence_status': parsed['status'],
            'ppqn': ppqn, 'note_on_count': len(parsed['notes']),
            'end_tick': parsed['end_tick'], 'tone_bytes': sequence - tone,
            'sequence_bytes': dsp - sequence, 'dsp_bytes': end - dsp,
            'tone_sha256': digest(ss_bytes[tone:sequence]),
            'sequence_sha256': digest(ss_bytes[sequence:dsp]),
            'dsp_sha256': digest(ss_bytes[dsp:end]),
            'payload_sha256': digest(ss_bytes[tone:end]),
            'mapping_adopted': False, 'identity_verified': False,
        })
    table_bytes, extents = comparator.extents(ps_bytes, 'paired')
    ps_records, empty = [], []
    for index, (start, end) in enumerate(extents):
        if end - start < 16:
            empty.append(index)
            continue
        vh = start + struct.unpack_from('<I', ps_bytes, start)[0]
        if not start + 8 <= vh <= end or ps_bytes[vh:vh + 4] != b'pBAV':
            raise ValueError('invalid PS record bounds')
        parsed = seq.parse(ps_bytes[start + 8:vh])
        if not parsed['events'] or not parsed['events'][-1].get('end'):
            raise ValueError(f'PS {index}: missing end marker')
        notes = [{'channel': event['status'] & 15, 'key': event['data'][0],
                  'tick': event['tick']} for event in parsed['events']
                 if event.get('status', 0) >> 4 == 9 and event['data'][1] > 0]
        ps_records.append({'ps_archive_index': index, 'notes': notes,
                           'ppqn': parsed['ppqn'], 'initial_tempo_us': parsed['initial_tempo_us'],
                           'end_tick': parsed['events'][-1]['tick']})
    # Reproduce legacy algorithm in memory, without emitting score event lists.
    old_catalog = [comparator.grams([(n['channel'], n['key']) for n in r['notes']]) for r in ss_records]
    feature_catalogs = {}
    for label, length, rhythm in [('pitch6', 6, False), ('pitch8', 8, False), ('normalized_rhythm6', 6, True)]:
        feature_catalogs[label] = {r['archive_record_index']: features(r['notes'], length, rhythm) for r in ss_records}
    duplicate_sets = duplicates(registrations, 'payload_sha256')
    rows = []
    for record in ps_records:
        g = comparator.grams([(n['channel'], n['key']) for n in record['notes']])
        scores = sorted(((len(g & group), index) for index, group in enumerate(old_catalog)), key=lambda pair: (-pair[0], pair[1]))
        top, runner = scores[0][0], scores[1][0]
        legacy = {'best_indices': [index for score, index in scores if score == top] if top else [],
                  'shared_fragments': top, 'runner_shared_fragments': runner,
                  'query_fragments': len(g), 'triage_threshold_pass': top >= 10 and top >= 2 * max(1, runner)}
        metrics = {label: rank_features(features(record['notes'], length, rhythm), feature_catalogs[label])
                   for label, length, rhythm in [('pitch6', 6, False), ('pitch8', 8, False), ('normalized_rhythm6', 6, True)]}
        row = {key: value for key, value in record.items() if key != 'notes'}
        row.update(note_on_count=len(record['notes']), channels=len({n['channel'] for n in record['notes']}),
                   legacy=legacy, features=metrics,
                   evidence_label=classify(legacy, metrics['pitch6'], metrics['normalized_rhythm6'], duplicate_sets),
                   identity_verified=False, mapping_adopted=False, title=None)
        rows.append(row)
    return {
        'schema': 1, 'scope': 'PS F / SS F only, first SS traversal, read-only evidence inventory',
        'source_commit': COMMIT, 'parser_sources': [p1, p2, p3],
        'inputs': {'ps_f_bgm': {'bytes': len(ps_bytes), 'sha256': PS_SHA}, 'ss_f_bgm': {'bytes': len(ss_bytes), 'sha256': SS_SHA}},
        'warnings': ['No song identities or cue mappings are verified or adopted by this report.',
                     'Fragment counts, IDF scores, ratios and agreement labels are uncalibrated evidence, not confidence probabilities.',
                     'All channels retained; repeated accompaniment and simultaneous-note order can affect similarity.',
                     'No duration, controller sound, sample timbre, audio or gameplay routing validation.',
                     'Pitch and normalized-rhythm features share notes; their agreement is not independent corroboration.',
                     '65 registrations include identical payloads; neither registration count nor unique payload count is a song-title count.',
                     'Lost unpublished 52-candidate/12-uncertain table is not reconstructed byte-for-byte.'],
        'methods': {'legacy': 'Pinned 8-note pitch-class fragments, >=4 distinct absolute keys, >=10 shared and >=2x runner.',
                    'new_features': 'Channel-local 6/8-note transposition-invariant pitch-class windows, >=3 distinct pitch classes; set rather than frequency.',
                    'normalized_rhythm6': '6-note pitch windows plus consecutive onset gaps / median positive gap, rounded to eighths (ties-to-even).',
                    'weight': 'IDF = ln((65+1)/(registration document frequency+1))+1; duplicate registrations each count.',
                    'multi_feature_candidate': 'pitch6 and normalized_rhythm6 agree on a unique best index; each has >=10 shared fragments and >=2x weighted runner. No identity adoption.',
                    'ties': 'All top ties explicit. Index only sorts display; no ordinal or title prior.'},
        'counts': {'ps_intervals': len(extents), 'ps_table_bytes': table_bytes, 'ps_empty': len(empty), 'ps_nonempty': len(rows),
                   'ps_note_ons': sum(r['note_on_count'] for r in rows), 'ss_registrations': count,
                   'ss_unique_payloads': len({r['payload_sha256'] for r in registrations}),
                   'ss_statuses': dict(collections.Counter(r['sequence_status'] for r in registrations)),
                   'legacy_threshold_pass': sum(r['legacy']['triage_threshold_pass'] for r in rows),
                   'evidence_labels': dict(collections.Counter(r['evidence_label'] for r in rows)),
                   'formal_mappings_adopted': 0},
        'ps_empty_indices': empty,
        'exact_duplicate_groups': {part: duplicates(registrations, part + '_sha256') for part in ('tone', 'sequence', 'dsp', 'payload')},
        'ss_registrations': registrations, 'ps_review_rows': rows,
    }


def display_metric(metric):
    ids = '/'.join(map(str, metric['best_indices'])) or 'none'
    return f"{ids} ({metric['best_shared_fragments']})"


def markdown(report):
    c = report['counts']
    lines = ['# F-only correspondence evidence — not an adopted song map', '',
             f"Pinned source: `{COMMIT}`. PS {c['ps_nonempty']} nonempty / {c['ps_intervals']} intervals; SS {c['ss_registrations']} registrations / {c['ss_unique_payloads']} byte-distinct payloads. **Formal adopted mappings: 0.**", '',
             'SS33 and SS60 have identical tone, sequence, DSP and full payload bytes. Both remain registered cues; no merge or title identity decision is made.', '',
             'Numbers in parentheses are shared feature counts, not confidence. New columns use IDF-weighted rankings; all top ties are shown. “Multi-feature” is an uncalibrated triage label, not independent proof. Pitch8 alternatives and runner ratios are in the JSON.', '',
             f"Legacy threshold reproduced: {c['legacy_threshold_pass']} PS rows. Evidence labels: `{json.dumps(c['evidence_labels'], sort_keys=True)}`.", '',
             '| PS index | Note-ons | Legacy best (shared); threshold | Pitch6 best (shared) | Normalized rhythm6 best (shared) | Evidence label |',
             '|---:|---:|---|---|---|---|']
    for row in report['ps_review_rows']:
        old = row['legacy']
        old_id = '/'.join(map(str, old['best_indices'])) or 'none'
        old_value = f"{old_id} ({old['shared_fragments']}); {'pass' if old['triage_threshold_pass'] else 'no'}"
        lines.append(f"| {row['ps_archive_index']} | {row['note_on_count']} | {old_value} | {display_metric(row['features']['pitch6'])} | {display_metric(row['features']['normalized_rhythm6'])} | {row['evidence_label']} |")
    lines += ['', '## Required evidence before routing adoption', '',
              '- Verify candidates with melody/audio and independent title or in-game cue observations; shared motifs alone cannot establish identity.',
              '- Resolve ties and weak/conflicting rows without ordinal fallback. SS33/60 need cue-context evidence even though their payloads match.',
              '- Determine how all 65 SS registrations relate to the 60 nonempty PS entries; replacement, aliases and otherwise-unused entries are not inferred.',
              '- PS67/68 are short sequences (7/20 note-ons). Their gameplay role is not established; do not silently discard or label them sound effects.',
              '- The task context confirms SS31 as Mio. PS14 is a Koji technical playback cue, not an adopted Mio destination. The algorithms do not use these titles as priors.',
              '- Original Mio acceptance does not certify reconstruction/shared-driver output. This inventory runs no playback or audio quality test.',
              '- The lost unpublished review table was not recovered. This is a newly generated, reproducible evidence table, not its replacement identity.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ps-bgm', type=Path, default=HERE / 'inputs/ps-f/files/BGM.BIN')
    parser.add_argument('--ss-bgm', type=Path, default=RECOVERY / 'private/ss-recovered/inputs/ss-f/files/BGM.BIN')
    parser.add_argument('--output', type=Path, default=HERE / 'reports')
    args = parser.parse_args()
    report = make_report(args.ps_bgm, args.ss_bgm)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'CORRESPONDENCE_INVENTORY.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    (args.output / 'REVIEW_TABLE.md').write_text(markdown(report))
    print(json.dumps(report['counts'], indent=2))


if __name__ == '__main__':
    main()
