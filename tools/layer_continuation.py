"""Bounded source-tick continuation fixture, not a real-time scheduler.
No tempo generation, audio, allocation, envelope or same-tick gate ordering claim.
"""
import copy


def expand(plans, *, loop_start_tick, end_tick, traversals):
    if type(traversals) is not int or not 1 <= traversals <= 16:
        raise ValueError('bounded traversal count required')
    if type(end_tick) is not int or not 0 < end_tick <= 0xffffffff:
        raise ValueError('end tick')
    first, repeat = plans['first'], plans['loop']
    if repeat is None:
        if traversals != 1 or loop_start_tick is not None:
            raise ValueError('non-loop traversal')
        length = 0
    else:
        if type(loop_start_tick) is not int or not 0 <= loop_start_tick < end_tick:
            raise ValueError('loop start')
        length = end_tick - loop_start_tick
        if first['native_programs'] != repeat['native_programs']:
            raise ValueError('unified native profile required')
    rows = []
    for iteration in range(traversals):
        plan = first if iteration == 0 else repeat
        epoch = iteration * length
        for n in plan['notes']:
            if iteration and n['event_order'] <= plans['loop_start_event_order']:
                raise ValueError('intro note in steady traversal')
            row = copy.deepcopy(n)
            row.update(type='note', traversal=iteration, source_tick=n['tick'],
                       tick=n['tick'] + epoch, gate_due=n['tick'] + epoch + n['duration'])
            if not 0 < n['duration'] or row['gate_due'] > 0xffffffff:
                raise ValueError('gate duration overflow')
            rows.append(row)
        for c in plan['controls_and_flow']:
            if c['type'] not in ('controller', 'program', 'bend'):
                continue
            if iteration and c['event_order'] <= plans['loop_start_event_order']:
                raise ValueError('intro control in steady traversal')
            row = copy.deepcopy(c)
            row.update(traversal=iteration, source_tick=c['tick'], tick=c['tick'] + epoch)
            rows.append(row)
    for r in rows:
        if not 0 <= r['tick'] <= 0xffffffff:
            raise ValueError('tick overflow')
        if not 0 <= r['source_tick'] <= end_tick:
            raise ValueError('event outside traversal')
        if r['traversal'] and r['source_tick'] < loop_start_tick:
            raise ValueError('steady event before loop tick')
    # Sort by traversal before source order at a shared seam. Preserve layers'
    # input order. Gate deadlines are metadata, not inserted or truncated.
    rows.sort(key=lambda r: (r['tick'], r['traversal'], r['event_order']))
    return rows


def carried_controls(rows):
    """Raw controller/bend last-values at each note; absent means unspecified.
    This does not claim CC opcode interpretation or reset defaults. Program is
    already source-resolved, so invalid-program native semantics stay in planner.
    """
    state = [dict(controllers={}, bend=None) for _ in range(16)]
    snapshots = []
    for r in rows:
        ch = r['channel']
        if not 0 <= ch < 16:
            raise ValueError('channel')
        if r['type'] == 'controller':
            state[ch]['controllers'][r['controller']] = r['value']
        elif r['type'] == 'bend':
            state[ch]['bend'] = r['value']
        elif r['type'] == 'note':
            snapshots.append(dict(traversal=r['traversal'], event_order=r['event_order'],
                                  layer_index=r['layer_index'], state=copy.deepcopy(state[ch])))
    return snapshots
