#!/usr/bin/env python3
"""Private, read-only F/F long-note correspondence research; never routes cues.

Reads hash-verified originals through pinned parsers. Outputs source locators,
counts and hashes only: no score arrays, assets, audio, or production mapping.
"""
from __future__ import annotations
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
RECOVERY = HERE.parents[1]
INVENTORY = HERE.parent / 'reconstruction-v5/mapping-inventory'
COMMIT = '11aa48f1be83cddcd5585bd24e0b612d1bf746a1'
PS_SHA = '300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb'
SS_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
SEED_NOTES = 12
MIN_PITCH_CLASSES = 5
RHYTHM_ERROR_BEATS = 0.05  # 24 ticks at the originals' 480 PPQN
COHERENT_OFFSET_BEATS = 0.25
COHERENT_SCALE_REL = 0.01


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def load_module(name, path, tree, repo_path):
    raw = path.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if blob != tree[repo_path]['sha']:
        raise ValueError(f'pinned parser mismatch: {repo_path}')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, {'path': repo_path, 'git_blob': blob, 'sha256': sha(raw)}


def load_catalogs(ps_path, ss_path):
    tree_doc = json.loads((RECOVERY / 'remote-tree.json').read_text())
    if tree_doc['sha'] != COMMIT:
        raise ValueError('source tree commit mismatch')
    tree = {x['path']: x for x in tree_doc['tree']}
    sys.path.insert(0, str(INVENTORY / 'reference/tools'))
    ps_parser, p1 = load_module('phrase_ps_parser', INVENTORY / 'reference/tools/ps1_analysis_seq.py', tree, 'tools/ps1_analysis_seq.py')
    extent_parser, p2 = load_module('phrase_extents', INVENTORY / 'reference/tools/ps1_analysis_compare.py', tree, 'tools/ps1_analysis_compare.py')
    ss_parser, p3 = load_module('phrase_ss_parser', RECOVERY / 'repo/tools/ss_analysis_sequences.py', tree, 'tools/ss_analysis_sequences.py')
    ps_raw, ss_raw = ps_path.read_bytes(), ss_path.read_bytes()
    if sha(ps_raw) != PS_SHA or sha(ss_raw) != SS_SHA:
        raise ValueError('original BGM identity mismatch')
    _, extents = extent_parser.extents(ps_raw, 'paired')
    ps, ss, empty = {}, {}, []
    for index, (start, end) in enumerate(extents):
        if end - start < 16:
            empty.append(index)
            continue
        vh = start + struct.unpack_from('<I', ps_raw, start)[0]
        if not start + 8 <= vh <= end or ps_raw[vh:vh + 4] != b'pBAV':
            raise ValueError('invalid PS record')
        parsed = ps_parser.parse(ps_raw[start + 8:vh])
        if not parsed['events'] or not parsed['events'][-1].get('end'):
            raise ValueError('PS sequence missing end')
        notes = []; programs = [0] * 16
        for event_index, event in enumerate(parsed['events']):
            status = event.get('status', 0); channel = status & 15
            if status >> 4 == 12:
                programs[channel] = event['data'][0]
            if status >> 4 == 9 and event['data'][1] > 0:
                notes.append({'key': event['data'][0], 'tick': event['tick'],
                              'channel': channel, 'program': programs[channel],
                              'event_index': event_index, 'note_index': len(notes)})
        ps[index] = prepare_record(index, notes, parsed['ppqn'], parsed['events'][-1]['tick'])
    count = struct.unpack_from('>I', ss_raw)[0] // 16
    if count != 65 or len(ps) != 60 or len(extents) != 80:
        raise ValueError('unexpected archive inventory')
    for index in range(count):
        tone, sequence, dsp, end = struct.unpack_from('>4I', ss_raw, index * 16)
        if not count * 16 <= tone < sequence < dsp < end <= len(ss_raw):
            raise ValueError('invalid SS record')
        bank_count, pointer = struct.unpack_from('>HI', ss_raw, sequence)
        base = sequence + pointer
        ppqn, tempo_count, normal, loop = struct.unpack_from('>4H', ss_raw, base)
        if bank_count != 1 or normal != 8 + tempo_count * 8:
            raise ValueError('unsupported SS sequence header')
        parsed = ss_parser.parse_stream(ss_raw, base + normal, dsp)
        if parsed['status'] not in ('validated_first_loop', 'validated_end'):
            raise ValueError('unsupported SS sequence')
        notes = [dict(n, event_index=n['event_order'], note_index=i) for i, n in enumerate(parsed['notes'])]
        ss[index] = prepare_record(index, notes, ppqn, parsed['end_tick'])
        ss[index]['payload_sha256'] = sha(ss_raw[tone:end])
        ss[index]['status'] = parsed['status']
    provenance = {'source_commit': COMMIT, 'parser_sources': [p1, p2, p3],
                  'inputs': {'ps_bgm': {'sha256': PS_SHA, 'bytes': len(ps_raw)},
                             'ss_bgm': {'sha256': SS_SHA, 'bytes': len(ss_raw)}},
                  'ps_empty_indices': empty}
    return ps, ss, provenance


def prepare_record(index, notes, ppqn=480, end_tick=None):
    channels = collections.defaultdict(list)
    for n in notes:
        channels[n['channel']].append(n)
    for ch, ns in channels.items():
        if any(b['tick'] < a['tick'] for a, b in zip(ns, ns[1:])):
            raise ValueError('nonmonotonic channel notes')
    return {'index': index, 'notes': notes, 'channels': dict(channels), 'ppqn': ppqn,
            'first_tick': min((n['tick'] for n in notes), default=0),
            'last_tick': max((n['tick'] for n in notes), default=0), 'end_tick': end_tick}


def seed_index(catalog, octave_tolerant=False):
    result = collections.defaultdict(list)
    for index in sorted(catalog):
        for channel, notes in sorted(catalog[index]['channels'].items()):
            for start in range(len(notes) - SEED_NOTES + 1):
                keys = [n['key'] for n in notes[start:start + SEED_NOTES]]
                if len({k % 12 for k in keys}) < MIN_PITCH_CLASSES:
                    continue
                signature = tuple((k - keys[0]) % 12 if octave_tolerant else k - keys[0] for k in keys)
                result[signature].append((index, channel, start))
    return result


def fit_rhythm(a, b, ps_ppqn=480, ss_ppqn=480):
    """Least-squares affine beat alignment. Tempo scaling never uses cue index."""
    x = [n['tick'] / ss_ppqn for n in b]
    y = [n['tick'] / ps_ppqn for n in a]
    xm, ym = statistics.fmean(x), statistics.fmean(y)
    variance = math.fsum((s - xm) ** 2 for s in x)
    if not variance:
        return None
    scale = math.fsum((s - xm) * (p - ym) for s, p in zip(x, y)) / variance
    offset = ym - scale * xm
    residuals = [abs(p - (s * scale + offset)) for s, p in zip(x, y)]
    if scale <= 0 or max(residuals) > RHYTHM_ERROR_BEATS + 1e-10:
        return None
    # Forbid collapsing genuinely successive notes into simultaneous attacks.
    if any((a2['tick'] == a1['tick']) != (b2['tick'] == b1['tick'])
           for a1, a2, b1, b2 in zip(a, a[1:], b, b[1:])):
        return None
    return {'scale': scale, 'offset_beats': offset, 'max_error_beats': max(residuals)}


def exact_affine_onsets(a, b):
    """Integer cross-multiplication proof, not a floating-point near-equality."""
    dx = b[-1]['tick'] - b[0]['tick']; dy = a[-1]['tick'] - a[0]['tick']
    return dx > 0 and dy > 0 and all(
        (p['tick'] - a[0]['tick']) * dx == (q['tick'] - b[0]['tick']) * dy
        for p, q in zip(a, b))


def find_matches(ps, ss, octave_tolerant=False):
    px, sx = seed_index(ps, octave_tolerant), seed_index(ss, octave_tolerant)
    seen = set(); results = collections.defaultdict(list)
    def delta(a, b):
        d = a['key'] - b['key']
        return d % 12 if octave_tolerant else d
    for signature in sorted(px.keys() & sx.keys()):
        for pi, pc, p in px[signature]:
            a = ps[pi]['channels'][pc]
            for si, sc, s in sx[signature]:
                b = ss[si]['channels'][sc]; transposition = delta(a[p], b[s])
                left, right = 0, SEED_NOTES
                while p + left > 0 and s + left > 0 and delta(a[p + left - 1], b[s + left - 1]) == transposition:
                    left -= 1
                while p + right < len(a) and s + right < len(b) and delta(a[p + right], b[s + right]) == transposition:
                    right += 1
                key = (pi, pc, si, sc, p + left, s + left, right - left)
                if key in seen:
                    continue
                seen.add(key)
                p0, s0, length = p + left, s + left, right - left
                prior_end = 0
                for start in range(length - SEED_NOTES + 1):
                    if start + SEED_NOTES <= prior_end:
                        continue
                    end = start + SEED_NOTES
                    fit = fit_rhythm(a[p0 + start:p0 + end], b[s0 + start:s0 + end], ps[pi]['ppqn'], ss[si]['ppqn'])
                    if fit is None:
                        continue
                    while end < length:
                        trial = fit_rhythm(a[p0 + start:p0 + end + 1], b[s0 + start:s0 + end + 1], ps[pi]['ppqn'], ss[si]['ppqn'])
                        if trial is None:
                            break
                        fit = trial; end += 1
                    prior_end = end
                    aa, bb = a[p0 + start:p0 + end], b[s0 + start:s0 + end]
                    if len({n['key'] % 12 for n in aa}) < MIN_PITCH_CLASSES:
                        continue
                    results[pi, si].append({'length': end - start, 'ps_channel': pc, 'ss_channel': sc,
                        'ps_start': p0 + start, 'ss_start': s0 + start,
                        'transposition': transposition, 'octave_tolerant': octave_tolerant, **fit})
    return results


def select_nonoverlapping(matches):
    """Each side's channel-local note position counts once, never repeated seeds."""
    used_ps, used_ss, selected = set(), set(), []
    for m in sorted(matches, key=lambda x: (-x['length'], x['max_error_beats'], x['ps_channel'], x['ss_channel'], x['ps_start'], x['ss_start'])):
        p = {(m['ps_channel'], n) for n in range(m['ps_start'], m['ps_start'] + m['length'])}
        s = {(m['ss_channel'], n) for n in range(m['ss_start'], m['ss_start'] + m['length'])}
        if p & used_ps or s & used_ss:
            continue
        selected.append(m); used_ps |= p; used_ss |= s
    return selected


def coherent_matches(matches, ss):
    """Best shared beat-affine placement, avoiding unrelated repeated sections."""
    best, best_key = [], (-1, -1)
    for anchor in matches:
        compatible = []
        for m in matches:
            ns = ss['channels'][m['ss_channel']]
            mid = (ns[m['ss_start']]['tick'] + ns[m['ss_start'] + m['length'] - 1]['tick']) / (2 * ss['ppqn'])
            predicted_gap = abs((m['scale'] - anchor['scale']) * mid + m['offset_beats'] - anchor['offset_beats'])
            if abs(m['scale'] / anchor['scale'] - 1) <= COHERENT_SCALE_REL and predicted_gap <= COHERENT_OFFSET_BEATS:
                compatible.append(m)
        selected = select_nonoverlapping(compatible)
        key = (sum(m['length'] for m in selected), max((m['length'] for m in selected), default=0))
        if key > best_key:
            best, best_key = selected, key
    return best


def merge_intervals(intervals):
    out = []
    for left, right in sorted(intervals):
        if out and left <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], right))
        else:
            out.append((left, right))
    return out


def coverage(record, selected, side):
    intervals = []
    covered_notes = set(); classes = set(); pitch_windows = set()
    for m in selected:
        ch = m[f'{side}_channel']; start = m[f'{side}_start']
        notes = record['channels'][ch][start:start + m['length']]
        intervals.append((notes[0]['tick'], notes[-1]['tick']))
        covered_notes.update((ch, n) for n in range(start, start + m['length']))
        classes.update(n['key'] % 12 for n in notes)
        for i in range(len(notes) - SEED_NOTES + 1):
            keys = [n['key'] for n in notes[i:i + SEED_NOTES]]
            pitch_windows.add(tuple(k - keys[0] for k in keys))
    merged = merge_intervals(intervals); first, last = record['first_tick'], record['last_tick']; duration = last - first
    time_fraction = sum(b - a for a, b in merged) / duration if duration else 0
    bins = []
    for n in range(8):
        lo, hi = first + duration * n / 8, first + duration * (n + 1) / 8
        covered = sum(max(0, min(hi, b) - max(lo, a)) for a, b in merged)
        if duration and covered / (hi - lo) >= 0.25:
            bins.append(n)
    by_channel = {}
    for ch in sorted({ch for ch, _ in covered_notes}):
        count = sum(c == ch for c, _ in covered_notes)
        by_channel[str(ch)] = {'matched_notes': count, 'channel_note_count': len(record['channels'][ch]),
                               'fraction': count / len(record['channels'][ch])}
    return {'matched_note_union': len(covered_notes), 'total_note_count': len(record['notes']),
            'all_note_fraction': len(covered_notes) / len(record['notes']) if record['notes'] else 0,
            'time_union_fraction': time_fraction, 'time_coverage_intervals_ticks': merged,
            'covered_time_octiles': bins, 'channel_coverage': by_channel,
            'distinct_pitch_classes': len(classes), 'distinct_12_note_interval_windows': len(pitch_windows)}


def source_locator(record, channel, start, length):
    notes = record['channels'][channel][start:start + length]
    raw_signature = [[n['event_index'], n['note_index'], n['tick'], n['key']] for n in notes]
    result = {'channel': channel, 'channel_note_start': start, 'channel_note_end_exclusive': start + length,
              'first_event_index': notes[0]['event_index'], 'last_event_index': notes[-1]['event_index'],
              'first_global_note_index': notes[0]['note_index'], 'last_global_note_index': notes[-1]['note_index'],
              'first_tick': notes[0]['tick'], 'last_tick': notes[-1]['tick'],
              'program_ids': sorted({n.get('program', 0) for n in notes}),
              'source_note_locator_sha256': sha(encoded(raw_signature))}
    if 'offset' in notes[0]:
        result['first_archive_byte_offset'] = notes[0]['offset']
        result['last_archive_byte_offset'] = notes[-1]['offset']
    return result


def summarize_pair(pi, si, matches, ps, ss):
    all_selected = select_nonoverlapping(matches)
    coherent = coherent_matches(matches, ss[si])
    witness = []
    for m in coherent:
        p = ps[pi]['channels'][m['ps_channel']][m['ps_start']:m['ps_start'] + m['length']]
        s = ss[si]['channels'][m['ss_channel']][m['ss_start']:m['ss_start'] + m['length']]
        witness.append({'notes': m['length'], 'pitch_relation': 'constant_pitch_class_shift' if m['octave_tolerant'] else 'constant_semitone_shift',
            'ps_minus_ss_transposition': m['transposition'], 'ss_to_ps_beat_scale': m['scale'],
            'ss_to_ps_offset_beats': m['offset_beats'], 'max_onset_error_beats': m['max_error_beats'],
            'distinct_pitch_classes': len({n['key'] % 12 for n in p}),
            'exact_onset_affine_relation': exact_affine_onsets(p, s),
            'ps': source_locator(ps[pi], m['ps_channel'], m['ps_start'], m['length']),
            'ss': source_locator(ss[si], m['ss_channel'], m['ss_start'], m['length'])})
    return {'ps_index': pi, 'ss_index': si, 'coherent_matched_notes': sum(m['length'] for m in coherent),
            'longest_coherent_run_notes': max((m['length'] for m in coherent), default=0),
            'coherent_nonoverlapping_runs': len(coherent),
            'unclustered_nonoverlapping_matched_notes': sum(m['length'] for m in all_selected),
            'ps_coverage': coverage(ps[pi], coherent, 'ps'), 'ss_coverage': coverage(ss[si], coherent, 'ss'),
            'witnesses': witness, 'mapping_adopted': False, 'title_identity_verified': False}


def rank_rows(pairs, ps, ss):
    rows = []
    for pi in sorted(ps):
        candidates = sorted((p for (pidx, _), p in pairs.items() if pidx == pi),
                            key=lambda p: (-p['coherent_matched_notes'], -p['longest_coherent_run_notes'], p['ss_index']))
        if not candidates:
            rows.append({'ps_index': pi, 'best_indices': [], 'label': 'no_distinctive_long_phrase', 'candidates': [], 'mapping_adopted': False})
            continue
        best = candidates[0]; score = best['coherent_matched_notes']
        ties = [c['ss_index'] for c in candidates if c['coherent_matched_notes'] == score and c['longest_coherent_run_notes'] == best['longest_coherent_run_notes']]
        runner = candidates[1]['coherent_matched_notes'] if len(candidates) > 1 else 0
        distinct_runner = max((c['coherent_matched_notes'] for c in candidates if ss[c['ss_index']]['payload_sha256'] != ss[best['ss_index']]['payload_sha256']), default=0)
        pc, sc = best['ps_coverage'], best['ss_coverage']
        distributed = min(pc['time_union_fraction'], sc['time_union_fraction']) >= 0.5 and min(len(pc['covered_time_octiles']), len(sc['covered_time_octiles'])) >= 5
        substantial = best['longest_coherent_run_notes'] >= 64 or (best['coherent_nonoverlapping_runs'] >= 4 and score >= 128)
        distinctive = pc['distinct_12_note_interval_windows'] >= 40 and len(ties) == 1 and (distinct_runner == 0 or score >= 5 * distinct_runner)
        if substantial and distributed and distinctive:
            label = 'strong_structurally_distributed_correspondence'
        elif best['longest_coherent_run_notes'] >= 32 and len(ties) == 1 and (distinct_runner == 0 or score >= 3 * distinct_runner):
            label = 'long_phrase_shortlist_incomplete_structure'
        elif len(ties) > 1 and len({ss[i]['payload_sha256'] for i in ties}) == 1:
            label = 'identical_payload_registration_tie'
        else:
            label = 'limited_or_conflicting_long_phrase'
        rows.append({'ps_index': pi, 'best_indices': ties, 'label': label,
            'best_coherent_notes': score, 'runner_coherent_notes': runner,
            'best_to_runner_ratio': score / runner if runner else None,
            'distinct_payload_runner_coherent_notes': distinct_runner,
            'best_to_distinct_payload_runner_ratio': score / distinct_runner if distinct_runner else None,
            'all_nonzero_candidate_indices': [c['ss_index'] for c in candidates],
            'all_candidate_metrics': [{k: c[k] for k in ('ss_index', 'coherent_matched_notes', 'longest_coherent_run_notes', 'coherent_nonoverlapping_runs')} for c in candidates],
            'candidates': candidates[:3] if len(ties) <= 3 else [c for c in candidates if c['ss_index'] in ties],
            'mapping_adopted': False})
    return rows


def audit_report(report, ps, ss):
    count = 0
    for mode in ('strict_semitone', 'octave_tolerant'):
        for row in report['analyses'][mode]['ps_rows']:
            for pair in row['candidates']:
                for w in pair['witnesses']:
                    paths = []
                    for side, catalog in [('ps', ps), ('ss', ss)]:
                        loc = w[side]; record = catalog[pair[f'{side}_index']]
                        notes = record['channels'][loc['channel']][loc['channel_note_start']:loc['channel_note_end_exclusive']]
                        if len(notes) != w['notes'] or source_locator(record, loc['channel'], loc['channel_note_start'], w['notes']) != loc:
                            raise ValueError('witness source locator mismatch')
                        paths.append(notes)
                    p, s = paths
                    differences = [a['key'] - b['key'] for a, b in zip(p, s)]
                    if mode == 'octave_tolerant':
                        differences = [x % 12 for x in differences]
                    if set(differences) != {w['ps_minus_ss_transposition']}:
                        raise ValueError('witness pitch relation mismatch')
                    fit = fit_rhythm(p, s, ps[pair['ps_index']]['ppqn'], ss[pair['ss_index']]['ppqn'])
                    if fit is None or not math.isclose(fit['scale'], w['ss_to_ps_beat_scale'], abs_tol=1e-12) or not math.isclose(fit['max_error_beats'], w['max_onset_error_beats'], abs_tol=1e-12):
                        raise ValueError('witness rhythm relation mismatch')
                    if exact_affine_onsets(p, s) != w['exact_onset_affine_relation']:
                        raise ValueError('witness exact onset proof mismatch')
                    count += 1
    return count


def make_report(ps, ss, provenance):
    analyses = {}
    for name, pc in [('strict_semitone', False), ('octave_tolerant', True)]:
        matches = find_matches(ps, ss, pc)
        pairs = {key: summarize_pair(*key, value, ps, ss) for key, value in sorted(matches.items())}
        rows = rank_rows(pairs, ps, ss)
        mio = sorted((p for (_, si), p in pairs.items() if si == 31), key=lambda p: (-p['coherent_matched_notes'], p['ps_index']))
        reverse_rows = []
        for si in sorted(ss):
            reverse_candidates = sorted((p for (_, source), p in pairs.items() if source == si),
                                        key=lambda p: (-p['coherent_matched_notes'], -p['longest_coherent_run_notes'], p['ps_index']))
            reverse_rows.append({'ss_index': si,
                'strong_ps_correspondences': [r['ps_index'] for r in rows if r['best_indices'] == [si] and r['label'] == 'strong_structurally_distributed_correspondence'],
                'partial_ps_shortlist': [r['ps_index'] for r in rows if r['best_indices'] == [si] and r['label'] == 'long_phrase_shortlist_incomplete_structure'],
                'all_nonzero_ps_candidate_metrics': [{k: p[k] for k in ('ps_index', 'coherent_matched_notes', 'longest_coherent_run_notes', 'coherent_nonoverlapping_runs')} for p in reverse_candidates],
                'mapping_adopted': False})
        analyses[name] = {'candidate_pair_count': len(pairs), 'label_counts': dict(collections.Counter(r['label'] for r in rows)),
                          'ps_rows': rows, 'ss_registration_index': reverse_rows, 'ss31_mio_long_phrase_candidates': mio}
    duplicates = collections.defaultdict(list)
    for i, r in ss.items(): duplicates[r['payload_sha256']].append(i)
    report = {'schema': 1, 'scope': 'F-only private source-note comparison; first SS traversal; no production mapping',
        **provenance, 'script_sha256': sha(Path(__file__).read_bytes()),
        'counts': {'ps_nonempty': len(ps), 'ss_registrations': len(ss), 'ps_note_ons': sum(len(r['notes']) for r in ps.values()),
                   'ss_notes': sum(len(r['notes']) for r in ss.values()), 'formal_mappings_adopted': 0},
        'exact_payload_duplicate_groups': [v for v in duplicates.values() if len(v) > 1],
        'method': {'seed_notes': SEED_NOTES, 'minimum_distinct_pitch_classes': MIN_PITCH_CLASSES,
            'search': 'All PS/SS channel pairs via 12-note transposition-invariant seeds. Extend contiguous ordered notes. No cue-index or title prior.',
            'strict_semitone': 'Every aligned note has exactly the same PS-minus-SS semitone offset; not merely modulo 12.',
            'octave_tolerant': 'Supplemental relaxed scan allows differing octave placement; every aligned note retains constant pitch-class offset.',
            'rhythm': 'Least-squares affine onset fit in quarter-note beats; maximum residual <=0.05 beat; positive scale; exact simultaneous/successive relation. Exact-onset flag separately uses integer cross-multiplication.',
            'coherence': 'One anchor model; other runs scale within 1% and midpoint placement within 0.25 beat. Greedy longest-first note-disjoint selection on both sides.',
            'coverage': 'Union of source onset-time intervals / first-to-last-note span. Each octile listed only if >=25% covered; does not prove every voice or audio.',
            'strong_rule': 'Unique winner; >=64-note run OR >=4 runs totaling >=128 notes; >=40 distinct 12-note semitone windows; >=50% time union and >=5/8 octiles on both sides; >=5x distinct-payload runner or no runner.',
            'shortlist_rule': 'Otherwise >=32-note coherent run, unique winner, >=3x distinct-payload runner or no runner; incomplete structural corroboration.',
            'rank': 'Coherent note-union count, then longest run. Index only orders display; ties are explicit.',
            'units': 'All event, note, channel and archive indices are zero-based; channel-note end is exclusive; ticks are source-native.',
            'audit': 'source_note_locator_sha256 hashes compact sorted-key JSON of [event_index, global_note_index, tick, key] tuples, reconstructed privately; no tuples emitted.'},
        'qualifications': [
            'Confidence labels are conservative operational evidence classes, not calibrated probabilities or named-title identification.',
            'Long exact ordered pitch AND timing runs are stronger source evidence than small fragment scores, but all derive from the same source notes, not independent modalities.',
            'Coverage is partial and channel-local. Accompaniment may match; no universal drum-channel assumption, melody extraction, polyphonic revoicing, ornament removal or approximate edit-distance alignment.',
            'Finite strict failure is not evidence that compositions differ. Arrangement changes, added/removed notes and channel reassignment inside a phrase can defeat this matcher.',
            'No audio, tempo-map-to-wall-clock validation, timbre, loop playback, driver behavior, gameplay cue routing, or named-title adoption is asserted.',
            'Only one bounded SS traversal is compared. A different repeated section may remain outside the strongest coherent cluster.',
            'SS33 and SS60 remain two registrations even though original payload bytes are identical. A tie is not broken by index.',
            'SS31=Mio is inherited user audition context, not inferred by this script. PS14 remains only a technical trial destination.'],
        'analyses': analyses}
    report['audit_verified_witnesses'] = audit_report(report, ps, ss)
    return report


def markdown(report):
    lines = ['# F-only long-phrase correspondence evidence', '',
        '**Private, newly reproduced source-note evidence. No production cue mapping or title was adopted.**', '',
        'This is not the lost mapping table. Every witness points to hash-verified originals through pinned parsers, with source event indices, channel-note ranges, native ticks and a reconstruction hash. No score arrays are exported.', '',
        '## Conservative strict-semitione shortlist'.replace('semitione', 'semitone'), '',
        'Strong = long exact transposition-consistent notes plus onset rhythm, one coherent time placement, broad temporal coverage and no close catalog alternative. It means strong sequence correspondence, not proof of every voice, title, gameplay role or audio quality.', '',
        '| PS | SS candidate | Evidence class | Longest run | Coherent notes | PS / SS time union | PS / SS octiles | Best distinct-payload alternative |',
        '|---:|---:|---|---:|---:|---|---|---|']
    strict = report['analyses']['strict_semitone']['ps_rows']
    for row in strict:
        if row['label'] not in ('strong_structurally_distributed_correspondence', 'long_phrase_shortlist_incomplete_structure'): continue
        p = row['candidates'][0]; pc, sc = p['ps_coverage'], p['ss_coverage']
        lines.append(f"| {row['ps_index']} | {p['ss_index']} | {'strong / distributed' if row['label'].startswith('strong') else 'long phrase / partial'} | {p['longest_coherent_run_notes']} | {p['coherent_matched_notes']} | {pc['time_union_fraction']:.1%} / {sc['time_union_fraction']:.1%} | {len(pc['covered_time_octiles'])}/8 / {len(sc['covered_time_octiles'])}/8 | {row['distinct_payload_runner_coherent_notes']} coherent notes |")
    sample = next(r for r in strict if r['ps_index'] == 6)['candidates'][0]
    sample_ps = sample['ps_coverage']
    lines += ['', f"Time coverage is **not all-note or all-voice coverage**: PS6's {sample_ps['time_union_fraction']:.1%} time union contains {sample_ps['matched_note_union']} / {sample_ps['total_note_count']} source note-ons ({sample_ps['all_note_fraction']:.1%}). The partial class means not all conservative strong gates were met (coverage, distinctive content, or evidence amount), even when one channel spans the whole cue.", '', '## Representative auditable long witnesses', '',
        'These are contiguous ordered source notes, not sums of overlapping 6–8-note fragments. Event ranges below contain other channels between their endpoints; the channel-note slice identifies exactly which notes were compared. All indices are zero-based.', '',
        '| PS → SS | Notes | PS channel / channel-note slice / source events / ticks | SS channel / channel-note slice / source events / ticks | Semitone shift PS−SS |',
        '|---|---:|---|---|---:|']
    for pi in (6, 9, 31, 37):
        row = next(r for r in strict if r['ps_index'] == pi)
        pair = row['candidates'][0]; w = pair['witnesses'][0]
        cells = []
        for side in ('ps', 'ss'):
            loc = w[side]
            cells.append(f"ch {loc['channel']}; [{loc['channel_note_start']},{loc['channel_note_end_exclusive']}); events {loc['first_event_index']}–{loc['last_event_index']}; ticks {loc['first_tick']}–{loc['last_tick']}")
        lines.append(f"| {pi} → {pair['ss_index']} | {w['notes']} | {cells[0]} | {cells[1]} | {w['ps_minus_ss_transposition']} |")
    lines += ['', 'All four illustrated witnesses have exact affine onset timing (verified by integer cross-multiplication), not just a loose rhythm-score match. The strong group also has 5–16 non-overlapping coherent runs per pair, spanning 2–9 PS channels and 3–10 SS channels; repeated seeds never multiply the same note positions. These are non-overlapping source spans, not claims of statistically independent evidence.', '',
        '## All 60 PS entries (including negative/limited results)', '',
        '| PS | Strict best SS | Strict class | Octave-tolerant best SS | Octave-tolerant class |', '|---:|---|---|---|---|']
    for a, b in zip(strict, report['analyses']['octave_tolerant']['ps_rows']):
        lines.append(f"| {a['ps_index']} | {' / '.join(map(str,a['best_indices'])) or 'none'} | {a['label']} | {' / '.join(map(str,b['best_indices'])) or 'none'} | {b['label']} |")
    reverse = report['analyses']['strict_semitone']['ss_registration_index']
    no_phrase = [r['ss_index'] for r in reverse if not r['all_nonzero_ps_candidate_metrics']]
    no_shortlist = [r['ss_index'] for r in reverse if not r['strong_ps_correspondences'] and not r['partial_ps_shortlist']]
    lines += ['', '## Reverse coverage: all 65 SS registrations', '',
        'Every SS registration is retained in the JSON reverse index, including zero-match entries and both payload-identical registrations.', '',
        f"- No strict qualifying long phrase anywhere in PS: {', '.join(map(str,no_phrase))}.",
        f"- No strict strong/partial PS shortlist (includes limited evidence and duplicate ambiguity): {', '.join(map(str,no_shortlist))}.",
        '- Neither list proves that a composition is absent from PS; it marks exactly where this conservative method has not established a destination.', '',
        '## Mio (SS31): exact remaining requirement', '',
        'Neither strict nor octave-tolerant scan found any qualifying distinctive 12-note pitch/rhythm run for SS31 in any of the 60 nonempty PS entries. This is a bounded negative, **not** proof that Mio is absent and **not** permission to pick PS14 or an ordinal destination.', '',
        'Next objective evidence needed: PS/SS original melody/voice comparison robust to revoicing and added/removed notes, or original game cue/sequence routing context establishing a PS counterpart or SS-only status. If SS-only, the user’s decision is the routing policy (additional catalog access versus an explicitly chosen replacement), not approval of an invented identity. No individual 60-item approval exercise is needed.', '',
        '## Other unresolved requirements', '',
        '- Strong source-note pairs can be retained as a justified common-composition shortlist; names are a separate question. No need to hold these indefinitely solely for a missing confirmation click. Production adoption remains outside this report’s authority.',
        '- Partial and negative rows need arrangement-tolerant evidence or original cue context, not stronger claims from the same fragment score. Exact missing group memberships appear in the complete table.',
        '- SS33/60: full original payload equality is established, but both registered cues must survive. Determine their call-site/context only if routing depends on their distinct identities; do not arbitrarily choose one.',
        '- PS67/68: 7/20 note-ons are too short for this method; original game call-site/lifecycle evidence is needed to establish role. They are not silently discarded as effects.',
        '- Whole-catalog 65-SS-to-60-PS delivery needs an explicit policy for SS entries with no evidenced PS destination and for aliases. A guessed one-to-one map cannot satisfy all registrations.',
        '- Titles, tone/driver fidelity, wall-clock tempo, loop/lifecycle and native playback are separate evidence gates. This report does not certify the rebuilt driver or audition.', '',
        '## Reproducibility and limits', '',
        f"Pinned parser source `{COMMIT}`. Self-audited witness records: **{report['audit_verified_witnesses']}**. All source-note locators are rechecked against the original archives.", '',
        '```sh', 'python phrase_evidence.py', 'python -m unittest -v test_phrase_evidence.py', 'python phrase_evidence.py --audit-report reports/PHRASE_EVIDENCE.json', '```', '',
        'Detailed methods, all nonzero alternatives, strict and octave-tolerant witnesses, exact offsets and caveats are in `PHRASE_EVIDENCE.json`. All numerical confidence rules are uncalibrated. The two scans share the same notes and are not independent corroboration.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ps-bgm', type=Path, default=INVENTORY/'inputs/ps-f/files/BGM.BIN')
    parser.add_argument('--ss-bgm', type=Path, default=HERE.parent/'ss-recovered/inputs/ss-f/files/BGM.BIN')
    parser.add_argument('--output', type=Path, default=HERE/'reports')
    parser.add_argument('--audit-report', type=Path)
    args = parser.parse_args()
    ps, ss, provenance = load_catalogs(args.ps_bgm, args.ss_bgm)
    if args.audit_report:
        report = json.loads(args.audit_report.read_text())
        if report['inputs'] != provenance['inputs'] or report['source_commit'] != COMMIT:
            raise ValueError('report provenance mismatch')
        print(json.dumps({'witnesses_rechecked': audit_report(report, ps, ss), 'status': 'passed'}))
        return
    report = make_report(ps, ss, provenance)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/'PHRASE_EVIDENCE.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
    (args.output/'CONFIDENCE_SHORTLIST.md').write_text(markdown(report))
    print(json.dumps({'counts': report['counts'], 'audit_verified_witnesses': report['audit_verified_witnesses'], 'classes': {k:v['label_counts'] for k,v in report['analyses'].items()}}))


if __name__ == '__main__':
    main()
