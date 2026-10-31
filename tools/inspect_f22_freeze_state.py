#!/usr/bin/env python3
"""Inspect bounded diagnostics in the user's exact F22 DuckStation state."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path


STATE_SHA = '63d014e8c98dfc75474cdea85e096096da0e273382a52af1417fa2abac8b3319'
CORE_SHA = '8991f593d8d50c36daaeaac2ff9a5251be40ac968643813302af7f8f2a6dfce7'
EXE_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
IMAGE_SHA = '14c38dbe03539b4e021ce65589ad4b75c2702f7de60fd939f315a635c8d76051'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def model_native_read_timeout(exe, snapshot):
    """Bounded instruction experiments; helpers and frame changes are stubs."""
    from test_psf_resident_loader import Machine

    class SnapshotMachine(Machine):
        def __init__(self, code, entry):
            super().__init__(code, entry, [0] * 32)
            self.ram = bytearray(snapshot)

        @staticmethod
        def offset(address, size):
            address &= 0x1fffffff
            if address % size or address + size > 0x800000:
                raise ValueError('model address outside aligned RAM')
            return address

        def get(self, address, size=4):
            off = self.offset(address, size)
            return int.from_bytes(self.ram[off:off + size], 'little')

        def put(self, address, value, size=4):
            off = self.offset(address, size)
            self.ram[off:off + size] = (value & ((1 << (8 * size)) - 1)).to_bytes(size, 'little')

    def code(start, end):
        return {a: struct.unpack_from('<I', exe, 2048 + a - 0x80010000)[0]
                for a in range(start, end, 4)}

    frame = int.from_bytes(snapshot[0x12eba4:0x12eba8], 'little')
    started = int.from_bytes(snapshot[0x12efe0:0x12efe4], 'little')
    if (frame, started) != (29433, 28276):
        raise ValueError('unexpected read timeout counters')
    jump_table = struct.unpack_from('<13I', snapshot, 0x102bc)
    if jump_table[7] != 0x800594d0 or jump_table[2] != 0x800595e4:
        raise ValueError('unexpected native state dispatch table')
    results = []
    for advance in (0, 43, 44):
        m = SnapshotMachine(code(0x80106858, 0x80106998), 0x80106858)
        m.r[4], m.r[5], m.r[29], m.r[31] = 1, 0x801466aa, 0x801f0000, 0x80002000
        for count in range(300):
            if m.pc == 0x80002000:
                break
            if m.pc in (0x8010291c, 0x80106334, 0x801038c0):
                m.r[2] = frame + advance if m.pc == 0x8010291c else 0
                m.pc, m.next_pc = m.r[31], m.r[31] + 4
            else:
                m.step()
        else:
            raise ValueError('native read model exceeded its instruction bound')
        if m.load_hazards:
            raise ValueError('native read model encountered a load hazard')
        results.append({'synthetic_frame_advance': advance, 'return': m.r[2], 'instructions': count})
    if [x['return'] for x in results] != [96, 96, 0xffffffff]:
        raise ValueError('unexpected native read timeout behavior')

    transitions = []
    for value in (96, 0xffffffff):
        # Jump-table entry 0x87 selects this case; 0x80059264 is the
        # superficially similar but different case 0x88.
        m = SnapshotMachine(code(0x800594d0, 0x80059530), 0x800594d0)
        m.r[16], m.r[29], m.r[31] = 0x801466aa, 0x801f0000, 0x80002000
        for count in range(200):
            if m.pc == 0x800597e8:
                break
            if m.pc == 0x80106858:
                m.r[2], m.pc, m.next_pc = value, m.r[31], m.r[31] + 4
            else:
                m.step()
        else:
            raise ValueError('native worker model exceeded its instruction bound')
        if m.load_hazards:
            raise ValueError('native worker model encountered a load hazard')
        transitions.append({'stubbed_read_return': value, 'slot_state': m.get(0x80146818),
                            'slot_retry_counter': m.get(0x80146820), 'instructions': count})
    if [(x['slot_state'], x['slot_retry_counter']) for x in transitions] != [(0x87, 2), (0x82, 3)]:
        raise ValueError('unexpected native load worker transition')
    # The next dispatcher iteration for 0x82 uses this separate case.
    # Model its input after the previous case's timeout.
    m = SnapshotMachine(code(0x800595e4, 0x80059610), 0x800595e4)
    m.put(0x80146818, 0x82)
    m.put(0x80146820, 3)
    for _ in range(200):
        if m.pc == 0x800597e8:
            break
        m.step()
    else:
        raise ValueError('native retry transition exceeded its instruction bound')
    if m.load_hazards or (m.get(0x80146818), m.get(0x80146820)) != (0x83, 3):
        raise ValueError('unexpected retry transition')
    return {'snapshot_frame': frame, 'read_start_frame': started,
            'synthetic_timeout_cases': results, 'stubbed_worker_cases': transitions,
            'synthetic_next_slot_state': 0x83,
            'limits': ['Explicit helper stubs omit CD hardware, interrupts and helper side effects.',
                       'Frame changes are counterfactual; this does not resume the state or prove recovery.']}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state', type=Path, required=True)
    ap.add_argument('--core', type=Path, required=True)
    ap.add_argument('--original-exe', type=Path, required=True)
    ap.add_argument('--raw-image', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    raw, core, exe = args.state.read_bytes(), args.core.read_bytes(), args.original_exe.read_bytes()
    if sha(raw) != STATE_SHA or sha(core) != CORE_SHA or sha(exe) != EXE_SHA:
        raise ValueError('state or candidate identity mismatch')
    if raw[:8] != b'DUCCR\0\0\0':
        raise ValueError('unexpected DuckStation state version')
    ctype, compressed, unpacked, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or unpacked > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression geometry')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    lib.ZSTD_isError.argtypes = [ctypes.c_size_t]
    lib.ZSTD_isError.restype = ctypes.c_uint
    source = ctypes.create_string_buffer(raw[offset:offset + compressed])
    target = ctypes.create_string_buffer(unpacked)
    n = lib.ZSTD_decompress(target, unpacked, source, compressed)
    if lib.ZSTD_isError(n) or n != unpacked:
        raise ValueError('state decompression failed')
    data = target.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('8 MiB RAM marker mismatch')
    ram = bus + 71
    if ram + 0x800000 > len(data):
        raise ValueError('truncated RAM')
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[ram + 0x200000 + off:ram + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident core code does not match F22 candidate')

    def read(addr, length):
        off = addr & 0x1fffffff
        if off + length > 0x800000:
            raise ValueError('bounded RAM address outside 8 MiB')
        return data[ram + off:ram + off + length]

    def word(addr):
        return struct.unpack('<I', read(addr, 4))[0]

    queue_count = read(0x80145969, 1)[0]
    pointer = word(0x80145834)
    handle = word(0x80145820)
    if queue_count != 3 or not 0x80145838 <= pointer <= 0x8014595c or handle >= 8:
        raise ValueError('unexpected queue geometry')
    queued = [word(pointer + 4 * i) for i in range(queue_count)]
    status = word(0x801467d0 + 36 * handle)
    archive_start = word(0x8010ffcc + 19 * 8)
    archive_offset = word(0x801467d0 + 36 * handle + 16)
    if queued != [0x01000000, 0x02000000, 0x03005858] or handle != 2 or status != 0x87:
        raise ValueError('unexpected queued operations or load status')
    if archive_offset != archive_start & ~2047:
        raise ValueError('load position does not match aligned target entry')
    from test_psf_resident_loader import Machine
    address = 0x80059b38
    code = {a: struct.unpack_from('<I', exe, 2048 + a - 0x80010000)[0]
            for a in range(address, 0x80059b84, 4)}
    machine = Machine(code, address, [0] * 32)
    machine.r[4], machine.r[31] = handle, 0x80002000
    machine.put(0x801467d0 + 36 * handle, status)
    for steps in range(100):
        if machine.pc == 0x80002000:
            break
        machine.step()
    else:
        raise ValueError('load status function did not return')
    if machine.r[2] != 0xffffffff or machine.load_hazards:
        raise ValueError('unexpected load status function result')
    h = hashlib.sha256()
    with args.raw_image.open('rb') as image:
        for chunk in iter(lambda: image.read(1024 * 1024), b''):
            h.update(chunk)
    if h.hexdigest() != IMAGE_SHA:
        raise ValueError('diagnostic disc identity mismatch')
    expected = bytearray()
    disc_lba = 1330 + archive_offset // 2048
    with args.raw_image.open('rb') as image:
        for i in range(96):
            image.seek((disc_lba + i) * 2352)
            sector = image.read(2352)
            if len(sector) != 2352 or sector[15] != 2:
                raise ValueError('unexpected disc sector')
            expected.extend(sector[24:2072])
    buffer = read(0x801c0000, 96 * 2048)
    matching = [i for i in range(96)
                if buffer[i * 2048:(i + 1) * 2048] == expected[i * 2048:(i + 1) * 2048]]
    core_status = struct.unpack('<7I4B', read(0x8036ecc0, 32))
    main = struct.unpack('<7I', read(0x80375980, 28))
    latest = struct.unpack('<16I', read(0x8037599c, 64))
    blocked = struct.unpack('<16I', read(0x803759dc, 64))
    cpu_marker = b'\x03\0\0\0CPU'
    cpu = data.find(cpu_marker)
    if cpu < 0 or data.count(cpu_marker) != 1:
        raise ValueError('CPU state marker mismatch')
    pc_at = cpu + len(cpu_marker) + 16 + 34 * 4
    pc_words = struct.unpack_from('<16I', data, pc_at)
    result = {'status': 'BOUNDED_USER_STATE_DIAGNOSTICS', 'state_sha256': STATE_SHA,
              'bound_core_sha256': CORE_SHA, 'state_version': 82, 'ram_bytes': 0x800000,
              'native': {'queue_count': queue_count, 'load_stage': read(0x8014596a, 1)[0],
                         'bgm_state': read(0x8014596b, 1)[0], 'last_command': word(0x8014582c),
                         'queued_commands': queued, 'load_handle': handle, 'load_slot_state': status,
                         'load_slot_offset': archive_offset,
                         'status_function_return': '0xffffffff', 'modeled_instructions': steps,
                         'expected_disc_lba': disc_lba, 'buffer_sector_count': 96,
                         'same_position_matching_sectors': len(matching),
                         'target_archive_entry': 19, 'target_entry_start': archive_start,
                         'native_busy': word(0x8012d010)},
              'player': dict(zip(('ticks', 'source_steps', 'at_sample', 'source_fraction', 'event_budget',
                                  'record', 'quality', 'initialized', 'bound', 'busy', 'fault'), core_status)),
              'main_counters': list(main), 'latest_probe': list(latest), 'last_blocked_probe': list(blocked),
              'trial_fault': word(0x80371e44), 'custom_active': word(0x80371e48),
              'cpu': {'pc': pc_words[0], 'npc': pc_words[1], 'epc': pc_words[8],
                      'cause': pc_words[11], 'current_instruction_pc': pc_words[15]},
              'native_timeout_model': model_native_read_timeout(exe, data[ram:ram + 0x800000]),
              'limits': ['One snapshot cannot prove that a counter or device state remains stuck.',
                         'Code identity checked at five windows, not the entire mutable resident.',
                         'State is user-provided; no full RAM, screenshot or original game data is emitted.',
                         'A partially matching buffer may contain in-progress, stale or modified data; it does not prove read corruption.',
                         'No freeze cause or fix is established.']}
    if args.out.exists():
        raise ValueError('refusing to overwrite output')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
