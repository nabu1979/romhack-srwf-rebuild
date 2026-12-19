"""Host-only SFSC v2 codec; no runtime, VAB, audio, or legacy v1 conversion.

Header: <4s6I magic/version/ppqn/loop_start/end/event_count/body_bytes.
Note: tag(0x10|channel), <4BHH key/velocity/program/sample/pitch/region>,
uint32 VLQ duration. Other tags retain their explicit v1 field widths, but v1
headers are always rejected. Rows are already resolved and chronologically
ordered; equal-tick input order is preserved, including simultaneous layers.
Profile: program_count, sample_count, regions=[{program: int, sample: int}, ...].
Program IDs are SOURCE programs, not channel/lane-specific native VAB programs.
The runtime must map (source program, channel, region lane) to its native program.
Transport permits 256 samples; native VAB staging separately caps this at 255.
"""
import struct

HEADER = struct.Struct('<4s6I')
U32 = 0xffffffff
MAX_EVENTS = 100000


def integer(value, lo, hi, label):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(label + ' outside bounds')
    return value


def profile_bounds(profile):
    pc = integer(profile['program_count'], 1, 128, 'program count')
    sc = integer(profile['sample_count'], 1, 256, 'sample count')
    regions = profile['regions']
    if not isinstance(regions, (list, tuple)) or not 1 <= len(regions) <= 65536:
        raise ValueError('region count outside bounds')
    for r in regions:
        integer(r['program'], 0, pc - 1, 'region program')
        integer(r['sample'], 0, sc - 1, 'region sample')
    return pc, sc, regions


def vlq(value):
    integer(value, 0, U32, 'VLQ')
    out = bytearray([value & 127])
    value >>= 7
    while value:
        out.insert(0, 128 | (value & 127))
        value >>= 7
    return bytes(out)


def unvlq(data, pos):
    start, value = pos, 0
    for _ in range(5):
        if pos >= len(data):
            raise ValueError('truncated VLQ')
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 127)
        if value > U32:
            raise ValueError('VLQ overflow')
        if byte < 128:
            if bytes(data[start:pos]) != vlq(value):
                raise ValueError('noncanonical VLQ')
            return value, pos
    raise ValueError('VLQ too long')


def check_header(ppqn, loop_start_tick, end_tick):
    integer(ppqn, 1, U32, 'ppqn')
    integer(end_tick, 1, U32, 'end tick')
    if loop_start_tick is not None:
        integer(loop_start_tick, 0, end_tick - 1, 'loop start')


def encode(rows, *, ppqn, loop_start_tick, end_tick, profile):
    pc, sc, regions = profile_bounds(profile)
    check_header(ppqn, loop_start_tick, end_tick)
    if not isinstance(rows, (list, tuple)) or len(rows) > MAX_EVENTS:
        raise ValueError('event count')
    body, last = bytearray(), 0
    for r in rows:
        tick = integer(r['tick'], last, end_tick, 'event tick/order')
        body += vlq(tick - last)
        last = tick
        kind = r['type']
        ch = integer(r.get('channel', 0), 0, 15, 'channel')
        if kind == 'note':
            key = integer(r['key'], 0, 127, 'key')
            velocity = integer(r['velocity'], 1, 127, 'note-on velocity')
            program = integer(r['program'], 0, pc - 1, 'program')
            sample = integer(r['sample'], 0, sc - 1, 'sample')
            pitch = integer(r['pitch'], 1, 0x3fff, 'pitch')
            region = integer(r['region'], 0, len(regions) - 1, 'region')
            if regions[region]['program'] != program or regions[region]['sample'] != sample:
                raise ValueError('region/program/sample mismatch')
            duration = integer(r['duration'], 1, U32 - tick, 'duration')
            body.append(0x10 | ch)
            body += struct.pack('<4BHH', key, velocity, program, sample, pitch, region)
            body += vlq(duration)
        elif kind == 'controller':
            cc = integer(r['controller'], 0, 127, 'controller')
            val = integer(r['value'], 0, 127, 'controller value')
            body += bytes([0x20 | ch, cc, val])
        elif kind == 'program':
            # Raw MIDI program events may be invalid for the bank; resolver
            # diagnostics decide their effect. Notes must already be resolved.
            val = integer(r['value'], 0, 127, 'program event')
            body += bytes([0x30 | ch, val])
        elif kind == 'bend':
            val = integer(r['value'], 0, 127, 'source bend')
            body.append(0x40 | ch)
            body += struct.pack('<h', val)
        elif kind == 'tempo':
            if ch:
                raise ValueError('tempo channel must be zero')
            val = integer(r['value'], 1, U32, 'tempo')
            body.append(0x50)
            body += struct.pack('<I', val)
        else:
            raise ValueError('unknown event type')
    if len(body) > U32:
        raise ValueError('body size overflow')
    loop = U32 if loop_start_tick is None else loop_start_tick
    return HEADER.pack(b'SFSC', 2, ppqn, loop, end_tick, len(rows), len(body)) + body


def decode(data, *, profile):
    profile_bounds(profile)
    if len(data) < HEADER.size:
        raise ValueError('short header')
    magic, version, ppqn, loop, end, count, size = HEADER.unpack_from(data)
    if magic != b'SFSC' or version != 2:
        raise ValueError('SFSC version2 required; no implicit v1 compatibility')
    if count > MAX_EVENTS or len(data) != HEADER.size + size:
        raise ValueError('header count/size')
    header = dict(ppqn=ppqn, loop_start_tick=None if loop == U32 else loop, end_tick=end)
    check_header(**header)
    pos, tick, rows = HEADER.size, 0, []
    def take(n):
        nonlocal pos
        if pos + n > len(data):
            raise ValueError('truncated event')
        b = data[pos:pos + n]
        pos += n
        return b
    for _ in range(count):
        dt, pos = unvlq(data, pos)
        tick += dt
        if tick > end:
            raise ValueError('event tick overflow/end')
        tag = take(1)[0]
        kind, ch = tag >> 4, tag & 15
        if kind == 1:
            key, vel, program, sample, pitch, region = struct.unpack('<4BHH', take(8))
            duration, pos = unvlq(data, pos)
            r = dict(type='note', channel=ch, key=key, velocity=vel, program=program,
                     sample=sample, pitch=pitch, region=region, duration=duration)
        elif kind == 2:
            cc, val = take(2)
            r = dict(type='controller', channel=ch, controller=cc, value=val)
        elif kind == 3:
            r = dict(type='program', channel=ch, value=take(1)[0])
        elif kind == 4:
            r = dict(type='bend', channel=ch, value=struct.unpack('<h', take(2))[0])
        elif tag == 0x50:
            r = dict(type='tempo', value=struct.unpack('<I', take(4))[0])
        else:
            raise ValueError('unknown opcode')
        rows.append(dict(tick=tick, **r))
    if pos != len(data):
        raise ValueError('trailing bytes')
    # Same full profile/field checks on both directions; exact re-encoding also
    # rejects alternate encodings instead of silently normalizing malformed data.
    if encode(rows, profile=profile, **header) != data:
        raise ValueError('noncanonical transport')
    return header, rows
