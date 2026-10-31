#!/usr/bin/env python3
"""Inspect one identified, private F38 stop-failure state without exporting RAM."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

STATE = 'b7f131cf98c35596459ce2632fdfa55dba289ebc4e7150a1696358b52deb571f'
CORE = '254868fb084ba1cfffe653aa4db1fe47d9bb4b961df3499c4a221c2570e83032'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state', type=Path, required=True)
    p.add_argument('--core', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw, core = a.state.read_bytes(), a.core.read_bytes()
    if sha(raw) != STATE or sha(core) != CORE or a.out.exists():
        raise ValueError('input identity mismatch or output already exists')
    if raw[:4] != b'DUCC' or struct.unpack_from('<I', raw, 4)[0] != 92:
        raise ValueError('unexpected state format')
    kind, compressed, length, offset = struct.unpack_from('<4I', raw, 200)
    if kind != 2 or length > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    z = ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    z.ZSTD_decompress.restype = ctypes.c_size_t
    src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(length)
    if z.ZSTD_decompress(dst, length, src, compressed) != length:
        raise ValueError('decompression failed')
    data = dst.raw
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('unexpected RAM')
    ram = bus + 71
    for off in (0x1000, 0x10000, 0x20000, 0x40000, 0x60000):
        if data[ram + 0x200000 + off:ram + 0x200000 + off + 4096] != core[off:off + 4096]:
            raise ValueError('resident code mismatch')

    def at(addr, fmt):
        off = addr & 0x1fffffff
        if off + struct.calcsize(fmt) > 0x800000:
            raise ValueError('address outside 8 MiB RAM')
        return struct.unpack_from(fmt, data, ram + off)

    native, player, voice = 0x8046eef0, 0x8046c148, 22
    epoch_ptr, shadow_ptr = at(native, '<II')
    records_ptr, = at(shadow_ptr, '<I')
    epoch, note, session, voice_id = at(native + 56 + 24 * voice, '<QQIB')
    epoch_now, epoch_note, epoch_active, epoch_leased = at(epoch_ptr + 24 * voice, '<QQBB')
    lease_note, owner, vab, program, key, lease_valid = at(shadow_ptr + 16 + 16 * voice, '<IHHHHB')
    record = records_ptr + 54 * voice
    state, = at(record + 29, '<B')
    record_owner, = at(record + 16, '<h')
    record_vab, = at(record + 24, '<h')
    record_program, = at(record + 20, '<h')
    record_key, = at(record + 14, '<h')
    valid, = at(native + 632 + voice, '<B')
    native_fault, = at(native + 48, '<I')
    player_active, paused, fault, unbound, stopped = at(player + 4860, '<5B')
    bound, layer_fault, retain_tails, unresolved = at(player + 800 + 3888, '<4B')
    pinned, = at(player + 12, '<B')
    if (valid, epoch, note, session, voice_id, epoch_now, epoch_note, epoch_active, epoch_leased,
            lease_note, owner, vab, program, key, lease_valid, state, record_owner, record_vab,
            record_program, record_key, native_fault, player_active, fault, unbound, stopped,
            bound, layer_fault, unresolved, pinned) != (
            1, 88, 528, 2, 22, 89, 0, 1, 0, 528, 0, 1, 4, 35, 1, 0, 2, 0,
            21, 45, 0, 0, 0, 1, 0, 0, 0, 0, 1):
        raise ValueError('unexpected saved stop-failure fields: ' + repr((
            valid, epoch, note, session, voice_id, epoch_now, epoch_note, epoch_active, epoch_leased,
            lease_note, owner, vab, program, key, lease_valid, state, record_owner, record_vab,
            record_program, record_key, native_fault, player_active, fault, unbound, stopped,
            bound, layer_fault, unresolved, pinned)))
    result = {'status': 'BOUNDED_F38_STALE_TOKEN_OBSERVATION', 'state_sha256': STATE,
              'bound_core_sha256': CORE, 'resident_code_windows': 5, 'voice': voice,
              'old_token': {'valid': valid, 'epoch': epoch, 'note': note, 'session': session},
              'current_epoch_slot': {'epoch': epoch_now, 'note': epoch_note, 'active': epoch_active,
                                     'leased': epoch_leased},
              'old_shadow_lease': {'note': lease_note, 'owner': owner, 'vab': vab,
                                   'program': program, 'key': key, 'valid': lease_valid},
              'current_voice_record': {'state': state, 'owner': record_owner, 'vab': record_vab,
                                       'program': record_program, 'key': record_key},
              'player': {'active': player_active, 'paused': paused, 'fault': fault, 'unbound': unbound,
                         'stopped': stopped, 'pinned': pinned},
              'layer': {'bound': bound, 'fault': layer_fault, 'retain_tails': retain_tails,
                        'unresolved': unresolved},
              'native_fault': native_fault,
              'limits': ['One F38 diagnostic PC state, not the user-provided F22 state.',
                         'Snapshot does not prove the execution path that created the stale token.',
                         'No save state, RAM, audio or game media is exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
