"""Bounded arithmetic audit of a square PLFO held between target callbacks.

This is a source-model diagnostic, not an SPU/audio measurement. It never writes
music data, changes a profile, or promotes an unsupported rendering policy.
"""
from fractions import Fraction
from math import gcd


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(label)
    return value


def period(frequency):
    integer(frequency, 0, 31, 'source frequency code')
    return (((8 - (frequency & 3)) << 7) >> (frequency >> 2)) - 4


def fraction(value):
    return {'numerator': value.numerator, 'denominator': value.denominator,
            'decimal': float(value)}


def square_hold_report(frequency, callback_samples, *, initial_phase=0,
                       max_cycle_samples=20_000_000):
    """Compare exact square sign with a zero-order-held callback observation.

    initial_phase is measured in *source output samples* within the steady
    oscillator period. This API does not infer the unknown initial countdown,
    target callback cadence, physical SS slot identity or register-write delay.
    Both models have identical supplied phase; any mismatch is cadence alone.
    """
    p = period(frequency)
    cycle = 256 * p
    integer(callback_samples, 1, 1_000_000, 'callback samples')
    integer(initial_phase, 0, cycle - 1, 'initial source phase')
    integer(max_cycle_samples, 1, 100_000_000, 'diagnostic span cap')
    span = cycle * callback_samples // gcd(cycle, callback_samples)
    if span > max_cycle_samples:
        raise ValueError('joint period exceeds explicit diagnostic span cap')
    half = cycle // 2
    mismatch = source_edges = held_edges = 0
    last_source = ((span - 1 + initial_phase) % cycle) >= half
    last_held = ((((span - 1) // callback_samples) * callback_samples
                  + initial_phase) % cycle) >= half
    for at in range(span):
        source = ((at + initial_phase) % cycle) >= half
        held = (((at // callback_samples) * callback_samples
                 + initial_phase) % cycle) >= half
        mismatch += source != held
        source_edges += source != last_source
        held_edges += held != last_held
        last_source, last_held = source, held
    hz = Fraction(44100, cycle)
    callback_hz = Fraction(44100, callback_samples)
    folded = hz % callback_hz
    alias = min(folded, callback_hz - folded)
    return dict(source_frequency_code=frequency,
                source_counter_period_samples=p,
                source_oscillator_period_samples=cycle,
                source_square_half_period_samples=half,
                source_frequency_hz=fraction(hz),
                source_edge_rate_hz=fraction(2 * hz),
                declared_callback_samples=callback_samples,
                declared_callback_hz=fraction(callback_hz),
                ideal_sampled_fundamental_alias_hz=fraction(alias),
                initial_phase_samples=initial_phase,
                joint_period_samples=span,
                source_edges_in_period=source_edges,
                held_edges_in_period=held_edges,
                mismatched_sign_samples=mismatch,
                mismatched_sign_fraction=fraction(Fraction(mismatch, span)),
                exact_square_sign=mismatch == 0,
                physical_timing_measured=False)


def fixed_wave_frequency(source_hz, playback_ratio):
    """A baked modulation is time-scaled by the same ratio as its carrier."""
    if not isinstance(source_hz, Fraction) or source_hz <= 0:
        raise ValueError('positive rational source frequency')
    if not isinstance(playback_ratio, Fraction) or playback_ratio <= 0:
        raise ValueError('positive rational playback ratio')
    return source_hz * playback_ratio


def phrase_bank_estimate(gate_frames, *, phases, existing_sample_bytes):
    """Gate-only upper construction size; not a minimum/impossibility proof.

    Explicitly stores each supplied note duration as one pitch4096 ADPCM
    one-shot for every requested phase, with one28-frame terminal block.
    Excludes release audio, VAB headers, variant-selection logic and all timing
    proofs. Sharing/compression or a different representation may cost less.
    """
    integer(phases, 1, 65536, 'phase variants')
    integer(existing_sample_bytes, 0, 0x7fffffff, 'existing sample bytes')
    if not isinstance(gate_frames, (list, tuple)) or not gate_frames:
        raise ValueError('explicit gate durations')
    sizes = []
    for frames in gate_frames:
        integer(frames, 1, 0x7fffffff, 'gate frames')
        sizes.append(((frames + 27) // 28 + 1) * 16)
    return dict(variant_phases=phases, gate_count=len(sizes),
                one_phase_gate_only_bytes=sum(sizes),
                explicit_all_phase_gate_only_bytes=sum(sizes) * phases,
                existing_sample_bytes=existing_sample_bytes,
                total_gate_only_bytes=existing_sample_bytes + sum(sizes) * phases,
                not_storage_lower_bound=True, release_audio_included=False,
                physical_timing_measured=False)
