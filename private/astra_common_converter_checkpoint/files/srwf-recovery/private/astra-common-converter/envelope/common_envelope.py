"""Common non-HOLD/non-looplinked SCSP envelope timing candidate.

Source transition coordinates follow the pinned SCSP RunEG scalar model exactly,
including pre-update transition tests, using an event iterator rather than a
wall-clock horizon. Target fitting is explicitly approximate and unaccepted.
The previously supported D1R=DL=0 path is dispatched unchanged, byte-for-byte.
This module has no asset I/O, player mutation, or hidden quality pass threshold.
"""
from bisect import bisect_right
from functools import lru_cache
import math

from ss_native_timing_fit import native_timing_plan as legacy_timing_plan
from ss_native_timing_fit import native_phase_seconds
from ss_envelope_plan import fit
from ss_reference_envelope import advance, attenuation_gain, key_scale

FS = 44100


@lru_cache(None)
def _clock_pattern(raw, scale):
    if not 0 <= raw <= 31 or not 0 <= scale <= 15:
        raise ValueError('source rate/scale bound')
    if raw == 0:
        return 1, ()
    rate = min(31, raw + scale)
    w = (24 - min(24, rate)) // 2
    alt = int(rate < 24 and rate % 2)
    period = 1 << (w + alt + 3)
    offsets = tuple(s for s in range(period)
                    if ((((s ^ (s - 1)) & (s ^ 1)) |
                         (((s ^ (s - 1)) & (s ^ 1)) >> alt)) >>
                        (w + alt)) & 1)
    return period, offsets


def _clocks_after(raw, scale, clock):
    """All source EG enabled clocks strictly after clock, no time horizon."""
    period, offsets = _clock_pattern(raw, scale)
    if not offsets:
        return
    cycle, phase = divmod(clock, period)
    index = bisect_right(offsets, phase)
    while True:
        if index == len(offsets):
            index = 0
            cycle += 1
        yield cycle * period + offsets[index]
        index += 1


def _gain(level):
    return float(attenuation_gain(level)) / float(attenuation_gain(0))


@lru_cache(None)
def source_transitions(ar, d1, d2, rr, dl, scale, start_clock=0):
    """Exact Attack→D1→D2 transitions under constant pitch/global clock.

    Return times relative to keyon at start_clock. No keyoff occurs in this
    measurement. A missing phase transition is represented by None, not a
    guessed timeout. HOLD/LPSLNK are not in this function's domain.
    """
    if any(type(x) is not int or not 0 <= x <= 31 for x in (ar, d1, d2, rr, dl)):
        raise ValueError('source rate/level bound')
    if type(scale) is not int or not 0 <= scale <= 15:
        raise ValueError('source scale bound')
    if type(start_clock) is not int or start_clock < 0:
        raise ValueError('source clock bound')
    initial = 0 if ar + scale >= 32 else 640
    level = initial
    if level and ar == 0:
        return dict(attack_complete_frame=None, attack_to_decay1_frame=None,
                    decay1_to_decay2_frame=None, decay1_duration_frames=None,
                    transition_attenuation=None, transition_gain=None,
                    terminal_phase='attack_held', initial_attenuation=initial)
    if level:
        for clock in _clocks_after(ar, scale, start_clock):
            level = advance(level, ar, scale, True, clock)
            if level == 0:
                attack_complete = clock
                break
    else:
        attack_complete = start_clock
    # Original RunEG tests EnvLevelCache, so the transition is one sample later.
    attack_edge = attack_complete + 1
    level = 0
    if dl == 0:
        # A real D1 update still happens on this sample, then cached level 0
        # selects D2. Nonzero D1R therefore is not simply the legacy path.
        decay_edge = attack_edge + 1
        level = advance(level, d1, scale, False, decay_edge)
    elif d1 == 0:
        return dict(attack_complete_frame=attack_complete-start_clock,
                    attack_to_decay1_frame=attack_edge-start_clock,
                    decay1_to_decay2_frame=None, decay1_duration_frames=None,
                    transition_attenuation=None, transition_gain=None,
                    terminal_phase='decay1_held', initial_attenuation=initial)
    else:
        # Each nonattack event increments by 1..8, less than one DL band (32).
        # At most 1023 monotone updates are needed to enter a valid target band.
        for clock in _clocks_after(d1, scale, attack_edge):
            level = advance(level, d1, scale, False, clock)
            if level >> 5 == dl:
                # Next sample performs one last D1 update before testing the
                # cached threshold. Preserve that update at fast source rates.
                decay_edge = clock + 1
                level = advance(level, d1, scale, False, decay_edge)
                break
            if level >> 5 > dl:
                raise AssertionError('source D1 skipped a 32-step DL band')
    return dict(attack_complete_frame=attack_complete-start_clock,
                attack_to_decay1_frame=attack_edge-start_clock,
                decay1_to_decay2_frame=decay_edge-start_clock,
                decay1_duration_frames=decay_edge-attack_edge,
                transition_attenuation=level, transition_gain=_gain(level),
                terminal_phase='decay2', initial_attenuation=initial)


@lru_cache(None)
def target_decay(shift, sl):
    """Existing PS diagnostic arithmetic, monotone native decay phase.

    This is not original PS core execution. Counter starts at zero at this phase,
    as in existing ss_envelope_plan. It terminates by state, not a time horizon.
    """
    if not 0 <= shift < 16 or not 0 <= sl < 16:
        raise ValueError('PS decay field bound')
    threshold = min(32767, (sl+1)*2048)
    level, counter, clock = 32767, 0, 0
    increment = max(1, 32768 >> max(0, shift-11))
    base = -8 * (1 << max(0, 11-shift))
    while True:
        delta = (base * level) >> 15
        wait = max(1, (32768-counter+increment-1)//increment)
        clock += wait
        counter = (counter+wait*increment) & 32767
        level = max(0, level+delta)
        if level <= threshold:
            return clock, level, threshold


@lru_cache(None)
def decay_fit(duration_frames, gain, instantaneous=False):
    """Quantized source D1 fit, with every mismatch explicit.

    A DL0 phase is a one-sample amplitude update, not a sustained decay. Match
    that step first; selecting the fastest target decay merely to match its
    duration would turn a zero/small source step into a 50 percent level loss.
    For nonzero DL retain the existing threshold-first/timing-second policy.
    """
    sl = min(range(16), key=lambda x: abs(min(32767, (x+1)*2048)/32767-gain))
    if instantaneous:
        candidates = [(abs(target_decay(shift,sl)[1]/32767-gain),
                       abs(target_decay(shift,sl)[0]-duration_frames),shift)
                      for shift in range(16)]
        _, _, shift = min(candidates)
    else:
        candidates = [(abs(target_decay(shift, sl)[0]-duration_frames), shift)
                      for shift in range(16)]
        _, shift = min(candidates)
    frames, level, threshold = target_decay(shift, sl)
    return dict(shift=shift, sl=sl, selection_policy=("match_DL0_amplitude_step_then_duration" if instantaneous else "closest_SL_then_D1_duration"), target_s=duration_frames/FS,
                actual_s=frames/FS, error_s=(frames-duration_frames)/FS,
                error_percent=(frames-duration_frames)/duration_frames*100,
                target_gain=gain, threshold_gain=threshold/32767,
                threshold_gain_error=threshold/32767-gain,
                actual_transition_gain=level/32767,
                actual_transition_gain_error=level/32767-gain,
                source_below_minimum_native_SL=(gain < 2048/32767),
                target_duration_above_max_native_decay=(duration_frames > max(target_decay(s,sl)[0] for s in range(16))))


def timing_plan(env, pitch):
    """Return (source timing targets, provisional PS ADSR fit).

    The unchanged subset deliberately has exactly the old return value, not an
    extra status field; consumers must label *all* such fits as approximations.
    Extended topology fits carry CANDIDATE_NOT_QUALITY_APPROVED and structural
    warnings, which must not be collapsed into game/audio acceptance.
    """
    if env['hold'] or env['loop_start_link']:
        raise ValueError('unsupported HOLD or loop-linked topology')
    if any(type(env[k]) is not int or not 0 <= env[k] <= 31
           for k in ('attack','decay1','decay2','release','decay_level')):
        raise ValueError('source rate/level bound')
    if not env['decay1'] and not env['decay_level']:
        return legacy_timing_plan(env, pitch)
    scale = key_scale(pitch, env['key_rate_scale'])
    transition = source_transitions(*(env[k] for k in ('attack','decay1','decay2','release','decay_level')), scale)
    if transition['terminal_phase'] == 'attack_held':
        raise ValueError('infinite attack unsupported by existing PS fitter')
    if transition['terminal_phase'] == 'decay1_held':
        # No D2 transition ever occurs. This is held sustain, not erased D1.
        # The current F used set has no such case, so do not add unaudited fit.
        raise ValueError('zero D1R/nonzero DL holds D1; target fit not validated')
    times = dict(attack_complete_s=native_phase_seconds(env['attack'],scale,True),
                 decay1_duration_s=transition['decay1_duration_frames']/FS,
                 decay1_transition_gain=transition['transition_gain'],
                 decay_minus20db_s=native_phase_seconds(env['decay2'],scale,False,20),
                 release_minus60db_s=native_phase_seconds(env['release'],scale,False,60))
    a = fit(times['attack_complete_s'],'attack')
    s = fit(times['decay_minus20db_s'],'sustain')
    r = fit(times['release_minus60db_s'],'release')
    d = decay_fit(transition['decay1_duration_frames'],transition['transition_gain'],env['decay_level']==0)
    adsr1 = (int(a['exponential'])<<15)|(a['shift']<<10)|(a['step']<<8)|(d['shift']<<4)|d['sl']
    adsr2 = (int(s['exponential'])<<15)|(1<<14)|(s['shift']<<8)|(s['step']<<6)|(1<<5)|r['shift']
    warnings = []
    if d['source_below_minimum_native_SL']:
        warnings.append('source_D1_transition_below_native_SPUSL_minimum')
    if d['target_duration_above_max_native_decay']:
        warnings.append('source_D1_duration_exceeds_native_decay_at_selected_SL')
    return times,dict(adsr1=adsr1,adsr2=adsr2,attack=a,decay=d,sustain=s,release=r,
                      status='CANDIDATE_NOT_QUALITY_APPROVED',
                      source_transition_attenuation=transition['transition_attenuation'],
                      source_transition=transition,
                      structural_warnings=warnings,
                      target_model='existing PS diagnostic arithmetic; independent phase-counter reset, not PS core')


native_timing_plan = timing_plan
