#!/usr/bin/env python3
"""Audit planned silent timers against source bank and carried program state."""
import argparse
import hashlib
import json
import sys
from pathlib import Path


AUTHORITY = "2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab"
SOURCES = {
    "srwf-recovery/private/astra-common-converter/common_pipeline.py": "6dffbb4bd17a446eaa6a70cae651d83a47ed6c3a7f7ac82412658d6b076a4e38",
    "srwf-code-recovery/tools/ss_layer_plan.py": "c79510a073142ece710035989f38d260ad4ed474649b030c81839013c44c28d1",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audit_phase(phase, initial, bank, sidecar):
    programs = list(initial)
    actions = [(c['event_order'], 'control', c) for c in phase['controls_and_flow']]
    groups = {}
    for note in phase['notes']:
        groups.setdefault(note['event_order'], []).append(note)
    actions += [(order, 'note', group) for order, group in groups.items()]
    actions += [(n['event_order'], 'silent', n) for n in phase['silent_notes']]
    actions.sort(key=lambda x: x[0])
    if len({a[0] for a in actions}) != len(actions):
        raise ValueError('duplicate source event order')
    emitted = []
    for control in phase['controls_and_flow']:
        if control['type'] in ('program', 'controller', 'bend'):
            emitted.append((control['tick'], control['event_order']))
    emitted += [(n['tick'], n['event_order']) for n in phase['notes']]
    emitted.sort()
    expected_silent = []
    stale_metadata = 0
    for order, kind, obj in actions:
        if kind == 'control':
            if obj['type'] == 'program' and obj['value'] < bank['instrument_count']:
                programs[obj['channel']] = obj['value']
            continue
        note = obj if kind == 'silent' else obj[0]
        effective = programs[note['channel']]
        regions = [r for r in bank['instruments'][effective]['regions']
                   if r['key_low'] <= note['key'] <= r['key_high']]
        if kind == 'silent':
            if regions:
                raise ValueError(f'silent event {order} has matching source regions')
            stale_metadata += note['program'] != effective
            expected_silent.append({'before_event_index': sum(key < (note['tick'], order) for key in emitted),
                'tick': note['tick'], 'duration': note['duration'],
                'channel': note['channel'], 'key': note['key']})
        else:
            if not regions or len(regions) != len(obj):
                raise ValueError(f'layer count differs at event {order}')
            if any(n['program'] != effective for n in obj):
                raise ValueError(f'effective program differs at event {order}')
            offsets = [phase['regions'][n['region_id']]['region_offset'] for n in obj]
            if offsets != [r['region_offset'] for r in regions]:
                raise ValueError(f'source regions differ at event {order}')
    expected_silent.sort(key=lambda n: (n['tick'], n['before_event_index']))
    if expected_silent != sidecar or programs != phase['final_program_state']:
        raise ValueError('silent timer sidecar or final program state differs')
    return {'silent_events': len(expected_silent), 'stale_parser_program_fields': stale_metadata,
            'audible_source_events': len(groups)}


def main():
    if not __debug__:
        raise RuntimeError('Assertions are required')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    root, out = args.workspace.resolve(strict=True), args.out.resolve()
    if out.exists() or not out.is_relative_to(root):
        ap.error('output must be fresh and inside the restored workspace')
    for path, expected in SOURCES.items():
        if sha((root / path).read_bytes()) != expected:
            raise ValueError(f'source identity mismatch: {path}')
    private = root / 'srwf-recovery/private'
    base = private / 'reconstruction-v5'
    sys.path[:0] = [str(private / 'astra-common-converter'), str(base)]
    import common_pipeline
    from prepare_canonical_candidate import verify_candidate
    candidate = base / 'canonical-candidate-v3'
    verify_candidate(candidate, AUTHORITY)
    raw = (private / 'ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
    driver = (private / 'ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    rows = []
    for record in range(65):
        source = common_pipeline.parse_record(raw, driver, record)
        cache = candidate / 'cache' / f'record-{record}'
        plan = json.loads((cache / 'shared-plans.json').read_text())
        first = audit_phase(plan['first'], [0] * 16, source['bank'], json.loads((cache / 'first-silent.json').read_text()))
        loop = None
        if plan['loop'] is not None:
            loop = audit_phase(plan['loop'], plan['first']['final_program_state'], source['bank'],
                               json.loads((cache / 'steady-silent.json').read_text()))
        rows.append({'record': record, 'first': first, 'loop': loop})
    verify_candidate(candidate, AUTHORITY)
    report = {'status': 'PASS_SOURCE_BANK_AND_SILENT_TIMER_AUDIT', 'candidate_identity': AUTHORITY,
              'source_sha256': SOURCES, 'records': rows,
              'limits': ['Static source/sidecar audit; no Saturn or PS1 runtime, audio, controller carry or actual voice allocation.',
                         'Parser program metadata in silent note objects may describe first traversal rather than carried state.',
                         'No Preview08 core identity or user-reported missing-note cause established.']}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(report['status'], len(rows))


if __name__ == '__main__':
    main()
