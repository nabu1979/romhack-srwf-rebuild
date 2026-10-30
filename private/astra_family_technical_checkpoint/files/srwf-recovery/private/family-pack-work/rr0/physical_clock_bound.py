"""Uninstalled lower bound for pinned DuckStation timer1 COUNT observations.

Preconditions (not established by this helper): source revision dd4a0eb77;
CPU100%; timer1 stays MODE0x100; a stable GPU timing configuration during each
interval; COUNT writes, if any, only reset tozero. No MMIO or timers are touched.
The GPU/COUNT read synchronization can lag one HBlank; endpoint phase costs a
second. Downward COUNT transitions are discarded, not modulo-unwrapped.
"""
REVISION = 'dd4a0eb77'
MIN_LINE_CRTC_TICKS = 3406  # smaller of pinned PAL3406/NTSC3413
FASTEST_CRTC_RATIO_NUMERATOR = 715909  # NTSC, versus PAL709379
CRTC_RATIO_DENOMINATOR = 451584
CPU_TICKS_PER_SPU_SAMPLE = 768
MAX_CREDITED_LINES_PER_INTERVAL = 1024  # keeps intermediate <2**31


def interval_lower_bound(previous, current):
    """Return conservative *elapsed* SPU samples, not an estimated timestamp."""
    if any(type(x) is not int or not 0 <= x <= 65535 for x in (previous, current)):
        raise ValueError('unsigned16 COUNT values required')
    lines = min(max(current - previous - 2, 0), MAX_CREDITED_LINES_PER_INTERVAL)
    if not lines:
        return 0
    # First -1 CRTC tick conservatively covers fractional system/CRTC conversion.
    # floor(floor(x *451584/715909)/768) == floor(x *588/715909).
    numerator = (lines * MIN_LINE_CRTC_TICKS - 1) * 588
    assert numerator < 2**31
    return numerator // FASTEST_CRTC_RATIO_NUMERATOR


def sequence_lower_bound(counts):
    return sum(interval_lower_bound(a, b) for a, b in zip(counts, counts[1:]))
