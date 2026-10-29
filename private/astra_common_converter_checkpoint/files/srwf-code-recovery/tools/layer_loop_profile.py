"""Unify first/steady native program IDs; no scheduling or musical-state reset.
A common immutable table is required before a loop changes its resolved region.
This helper intentionally does not generate PCM, envelopes, or executable media.
"""
import copy


def unify(plans):
    """Return copied first/loop plans sharing a capacity-checked native table.
    IDs are keyed by source program, channel, lane rather than traversal-local ID.
    The caller must keep controller, tempo, and voice continuation separate.
    """
    first = plans['first']
    repeat = plans['loop']
    traversals = [first] + ([] if repeat is None else [repeat])
    definitions = {}
    for p in traversals:
        if p['regions'] != first['regions'] or p['samples'] != first['samples']:
            raise ValueError('different bank/profile across traversal')
        old_ids = {}
        for row in p['native_programs']:
            old = row['native_program']
            key = (row['source_program'], row['channel'], row['lane'])
            if old in old_ids or key in old_ids.values():
                raise ValueError('duplicate native program identity')
            old_ids[old] = key
            definition = {k: v for k, v in row.items() if k != 'native_program'}
            if key in definitions and definitions[key] != definition:
                raise ValueError('conflicting native program definition')
            definitions[key] = definition
        for n in p['notes']:
            key = (n['program'], n['channel'], n['lane'])
            if old_ids.get(n['native_program']) != key:
                raise ValueError('note/native identity mismatch')
            if n['region_id'] not in definitions[key]['region_ids']:
                raise ValueError('note region missing from native program')
    keys = sorted(definitions)
    if len(keys) > 128:
        raise ValueError('shared native program capacity exceeded')
    table = [dict(copy.deepcopy(definitions[k]), native_program=i)
             for i, k in enumerate(keys)]
    lookup = {k: i for i, k in enumerate(keys)}
    result = copy.deepcopy(plans)
    for p in [result['first']] + ([] if repeat is None else [result['loop']]):
        p['native_programs'] = copy.deepcopy(table)
        for n in p['notes']:
            n['native_program'] = lookup[n['program'], n['channel'], n['lane']]
    result['scope'] = ('shared first/steady program-region profile only; '
                       'controller, tempo and active voice continuation unresolved')
    return result
