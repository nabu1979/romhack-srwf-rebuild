"""Evaluate finite, explicitly observed RR0 timing witnesses; never infer a clock.

This is an evidence checker, not a recorder, source certificate, or hardware
validator. Input timestamps must come from an identified emulator/SPU observation
that is independently reviewable. Host-generated 735 counters are refused.
No media, process memory, savestate, waveform, or native state is read here.
"""

REGION_BOUNDS = {0: (8904, 15), 9: (15120, 23)}


def integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(name)
    return value


def inspect(document):
    if document.get('clock') != 'observed-spu-output-sample':
        raise ValueError('An observed SPU output-sample clock is required, not nominal host time')
    if document.get('sample_rate') != 44100:
        raise ValueError('The declared contract is at 44100 samples/second')
    provenance = document.get('provenance')
    if not isinstance(provenance, str) or not provenance.strip():
        raise ValueError('Reviewable observation provenance is required')
    callbacks = document.get('callback_samples')
    if not isinstance(callbacks, list) or len(callbacks) < 2:
        raise ValueError('At least two successful-tail observations are required')
    for value in callbacks:
        integer(value, 'callback sample')
    gaps = [b - a for a, b in zip(callbacks, callbacks[1:])]
    if min(gaps) <= 0:
        raise ValueError('Callback observations must be strictly increasing')
    witnesses = document.get('notes')
    if not isinstance(witnesses, list) or not witnesses:
        raise ValueError('At least one RR0 note witness is required')
    rows = []
    for witness in witnesses:
        region = witness.get('region')
        if type(region) is not int or region not in REGION_BOUNDS:
            raise ValueError('Only current record9 RR0 regions0/9 are covered')
        length, required_callbacks = REGION_BOUNDS[region]
        on = integer(witness.get('on_callback_index'), 'on callback index')
        off = integer(witness.get('off_callback_index'), 'off callback index')
        if not on < off < len(callbacks):
            raise ValueError('Note callback bounds')
        # These are directly observed endpoints. In particular, an audio mix
        # that has no visible KOFF cannot supply a fabricated koff_effect sample.
        silence = integer(witness.get('sample_silent_sample'), 'sample-silent endpoint')
        koff = integer(witness.get('koff_effect_sample'), 'KOFF effect endpoint')
        if silence < callbacks[on] or koff < callbacks[off]:
            raise ValueError('Observed endpoint precedes its issuing callback')
        queue_span = callbacks[off] - callbacks[on]
        # Rearrangement of: silence - koff = length - queue_span + H.
        # H includes source-on/terminal and target-KOFF endpoint displacement.
        displacement = silence - koff + queue_span - length
        rows.append({
            'region': region,
            'callback_gap_count': off - on,
            'required_callback_gap_count': required_callbacks,
            'queue_span_samples': queue_span,
            'observed_endpoint_displacement_samples': displacement,
            'within_declared_H1470': displacement <= 1470,
            'sample_silent_before_or_at_KOFF': silence <= koff,
            'silence_to_KOFF_margin_samples': koff - silence,
            'compiled_minimum_gap_witnessed': off - on >= required_callbacks,
        })
    all_notes = all(row['within_declared_H1470']
                    and row['sample_silent_before_or_at_KOFF']
                    and row['compiled_minimum_gap_witnessed'] for row in rows)
    return {
        'status': 'FINITE_WITNESSES_MEET_DECLARATIONS' if min(gaps) >= 735 and all_notes else 'WITNESS_CONTRADICTS_DECLARATION',
        'minimum_observed_callback_gap_samples': min(gaps),
        'callback_interval_735_witnessed': min(gaps) >= 735,
        'notes': rows,
        'provenance': provenance,
        'universal_physical_timing_accepted': False,
        'limitations': [
            'Timestamp provenance must be independently reviewed; this tool cannot authenticate its truth.',
            'A finite trace cannot prove all future callbacks or battle/voice/SE workloads.',
            'A fault-free whole-song WAV alone does not reveal silent KOFF time or every callback.',
        ],
    }
