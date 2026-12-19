"""Host-only PMON arithmetic screen. No allocation, audio, MMIO or driver code.

Pinned DuckStation SampleVoice: signed previous adjacent voice sample after
ADSR, before L/R gain; source pitch range restricted to 1..0x3fff here.
This ideal integer control input is NOT an achievable ADPCM/interpolated wave.
"""
from math import gcd

DEN = 32768
MAX_PITCH = 16383


def pmon_pitch(base, previous_sample):
    if type(base) is not int or not 1 <= base <= MAX_PITCH:
        raise ValueError('positive unclipped base pitch')
    if type(previous_sample) is not int:
        raise ValueError('integer sample')
    factor = min(32767, max(-32768, previous_sample)) + DEN
    return min(((base * factor) >> 15) & 65535, MAX_PITCH)


def exact_factor_interval(base, target):
    if type(base) is not int or not 1 <= base <= MAX_PITCH:
        raise ValueError('positive unclipped base pitch')
    if type(target) is not int or not 0 <= target <= MAX_PITCH:
        raise ValueError('target pitch')
    ceildiv = lambda a, b: (a + b - 1) // b
    lo = max(0, ceildiv(target * DEN, base))
    hi = 65535 if target == MAX_PITCH else min(65535, ceildiv((target + 1) * DEN, base) - 1)
    return None if lo > hi else (lo, hi)


def shared_factor_interval(pairs):
    lo, hi = 0, 65535
    count = 0
    for base, target in pairs:
        count += 1
        interval = exact_factor_interval(base, target)
        if interval is None:
            return None
        lo, hi = max(lo, interval[0]), min(hi, interval[1])
        if lo > hi:
            return None
    if not count:
        raise ValueError('nonempty endpoint set')
    return lo, hi


def exact_loop_arithmetic(period_samples=256, block_samples=28, bytes_per_block=16):
    if any(type(v) is not int or v <= 0 for v in (period_samples, block_samples, bytes_per_block)):
        raise ValueError('positive integer sizes')
    samples = period_samples * block_samples // gcd(period_samples, block_samples)
    return dict(samples=samples, periods=samples // period_samples,
                blocks=samples // block_samples, bytes=samples // block_samples * bytes_per_block)
