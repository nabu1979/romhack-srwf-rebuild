"""SCSP address-boundary diagnostic, not a PCM converter or hardware proof.
Model the pinned existing Mednafen core's no-FM, no-shortwave address path.
One call performs boundary correction, exposes two interpolation addresses,
then advances Q14 phase. Envelope/key-on scheduling is outside this fixture.
"""
from dataclasses import dataclass

@dataclass
class State:
    address: int = 0
    phase: int = 0
    in_loop: bool = False
    reverse: bool = False


def step(s, start, end, mode, increment):
    if not (0 <= start <= 65535 and 0 <= end <= 65535 and
            0 <= mode <= 3 and 0 <= increment <= 0xffffffff):
        raise ValueError('register range')
    a, p, inside, rev = s.address, s.phase, s.in_loop, s.reverse
    access = True
    if not inside:
        if ((a + 1) & 65535) > start:
            if mode == 2:
                a = (a - start - end) & 65535
                rev = True
            inside = True
    else:
        ca = (1 + ((~a) if rev else a)) & 65535
        comp = start if rev and mode & 2 else end
        if bool(rev) != (ca > comp):
            if mode == 0:
                access = False
            if mode == 3:
                rev = not rev
                a = (a - 2 * end if rev else a + 2 * start) & 65535
            else:
                a = (a + end - start if rev and not mode & 2
                     else a + start - end) & 65535
    tmpa = (~a if rev else a) & 65535
    tmpp = (~p if rev else p) & 0xffffffff
    lookup = (tmpa, (tmpa + 1) & 65535, (tmpp >> 8) & 63, access)
    if access:
        p = (p + increment) & 0xffffffff
        a = (a + (p >> 14)) & 65535
        p &= 16383
    return State(a, p, inside, rev), lookup
