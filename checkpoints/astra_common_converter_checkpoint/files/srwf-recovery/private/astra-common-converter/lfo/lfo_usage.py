"""Conservative source-liveness proof for wheel-gated LFO, not an approximation.
Each newly allocated V2.20 voice masks depths when tone byte14 bit7 is set.
Only CC1 values with bit6 set turn them on. That command is note-local, not a
persistent channel state. If no ON command exists on any channel ever used by
this region across first/steady streams, its depths are always zero, including
release tails. Merely lacking an ON command *inside its gate* is insufficient.
"""
ENCODING_VERSION = 'source-v220-lfo-reachability-v1'

def analyze(plans, region_id, hardware_word, wheel_gated):
    if not isinstance(hardware_word,int) or not 0<=hardware_word<=65535:
        raise ValueError('hardware word')
    if not isinstance(region_id,int) or region_id<0:raise ValueError('region id')
    traversals=[plans['first']]+([]if plans['loop']is None else[plans['loop']])
    if any(region_id>=len(p['regions'])for p in traversals):raise ValueError('region bounds')
    notes=[n for p in traversals for n in p['notes']if n['region_id']==region_id]
    channels=sorted({n['channel']for n in notes})
    on_events=[dict(traversal=phase,event_order=e['event_order'],channel=e['channel'],value=e['value'])
        for phase,p in [('first',plans['first']),('steady',plans['loop'])]if p
        for e in p['controls_and_flow']
        if e['type']=='controller'and e['controller']==1 and(e['value']&64)and e['channel']in channels]
    has_depth=bool(hardware_word&0xe7)
    proven=bool(notes and wheel_gated and not on_events)
    effective=hardware_word&0xff18 if proven else hardware_word
    return dict(encoding=ENCODING_VERSION,region=region_id,source_hardware_word=hardware_word,
                effective_hardware_word=effective,used_channels=channels,used_layer_notes=len(notes),
                wheel_gated=bool(wheel_gated),has_modulation_depth=has_depth,
                cc1_on_events_on_used_channels=on_events,depths_proven_always_off=proven,
                treatment='exact_cc1_unreachable_depth_elision'if proven and has_depth else'unchanged',
                scope='Only this immutable first/steady stream set, fresh note allocation; no external CC1 injection.')
