"""Exact byte/word arithmetic of the pinned game's V2.20 velocity decoder.

This is not a generic MIDI velocity curve.  The four segment opcodes are
interpreted as the original 68000 dispatch at 0x3554..0x35fa, including its
wrap and final signed saturation.  No original program/table bytes embedded.
"""

def driver_v220_velocity(v, slopes, points, levels):
    """Return the source driver's 1..127 level for one 7-bit note velocity.

    Tables contain four opcode bytes and three breakpoint/base-level bytes.
    Comparison order is preserved, even for nonmonotonic breakpoint data.
    Nonzero velocity is a sequencer requirement, not imposed by this function:
    v=0 is intentionally tested because the source table interpreter accepts it.
    """
    if type(v) is not int or not 0 <= v <= 127:
        raise ValueError('velocity must be an integer in 0..127')
    if (len(slopes), len(points), len(levels)) != (4, 3, 3):
        raise ValueError('velocity table shape')
    if any(type(x) is not int or not 0 <= x <= 255
           for seq in (slopes, points, levels) for x in seq):
        raise ValueError('velocity table entries must be bytes')

    # Unsigned CMP.B/BLS selects the first inclusive upper boundary.
    segment = 0
    while segment < 3 and v > points[segment]:
        segment += 1
    base_x = points[segment - 1] if segment else 0
    base_y = levels[segment - 1] if segment else 0
    delta = (v - base_x) & 255  # SUB.B, never floating point interpolation.
    opcode = slopes[segment]
    mode = opcode & 7
    shift = opcode >> 4

    if mode in (0, 4):
        out = base_y
    elif mode == 2:
        out = delta + base_y
    elif mode == 6:
        out = base_y - delta
    elif mode in (3, 5):
        term = delta >> shift
        out = base_y + term if mode == 3 else base_y - term
    else:  # Dispatch 1/7: positive/negative multiply, optional 3/2 coefficient.
        if opcode & 8:  # carry from the preceding LSR.B #4 of opcode
            # Word operations wrap before LSR.W #3 (not after division).
            term = (((delta & 127) * 12 << shift) & 65535) >> 3
        else:
            term = (delta << shift) & 255
        out = base_y + term if mode == 1 else base_y - term

    out &= 255
    if out & 128:
        # BPL; ADD.B D6,D6; BMI: 0x80..bf -> 127, 0xc0..ff -> 0.
        out = 0 if out & 64 else 127
    return max(1, out & 127)
