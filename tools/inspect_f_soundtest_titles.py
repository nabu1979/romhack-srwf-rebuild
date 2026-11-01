#!/usr/bin/env python3
"""Compare original SS/PS sound-test title bytes; emit hashes, never game assets.

SS TSR pointers are relative to each pointer entry, not the table start.
The PS title resource is read from one hash-pinned REDESIGN04 capture.
"""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

IDENTITIES = {
    'ss_exe': 'a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409',
    'ss_tsr': 'a1433583e4dc97e3e71f37483b9e61a69e7723523dc5bb2e0a3e1c0b4b6d12b3',
    'ps_exe': '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d',
    'ps_state': '7cbebc1fea0f344061d81c4832caa479e3ad4181e4917c6f9bb9c673c07c06b3',
}

def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack_tsr(raw, limit=4*1024*1024):
    pos = bits = flags = 0
    out = bytearray()
    def byte():
        nonlocal pos
        if pos >= len(raw):
            raise ValueError('truncated TSR stream')
        value = raw[pos]
        pos += 1
        return value
    def bit():
        nonlocal bits, flags
        if not bits:
            flags, bits = byte(), 8
        value = flags >> 7
        flags = (flags << 1) & 255
        bits -= 1
        return value
    while True:
        if bit():
            if len(out) >= limit:
                raise ValueError('TSR output limit')
            out.append(byte())
            continue
        if bit():
            word = (byte() << 8) | byte()
            distance, count = (word >> 3) - 8192, word & 7
            if count:
                count += 2
            else:
                count = byte()
                if not count:
                    if pos != len(raw):
                        raise ValueError('trailing TSR data')
                    return bytes(out)
                count += 1
        else:
            count = bit()*2 + bit() + 2
            distance = byte() - 256
        if not 0 <= len(out) + distance < len(out):
            raise ValueError('TSR back-reference outside output')
        if len(out) + count > limit:
            raise ValueError('TSR output limit')
        for _ in range(count):
            out.append(out[len(out)+distance])


def relative(data, base, index, endian):
    entry = base + 4*index
    if not 0 <= entry <= len(data)-4:
        raise ValueError('pointer entry outside resource')
    target = entry + struct.unpack_from(endian+'I', data, entry)[0]
    if not 0 <= target < len(data):
        raise ValueError('relative pointer outside resource')
    return target


def title(data, offset):
    end = data.find(b'\xff', offset, min(offset+256, len(data)))
    if end < 0:
        raise ValueError('unterminated title')
    return data[offset:end]


def state_ram(raw):
    _, compressed, size, offset = struct.unpack_from('<4I', raw, 200)
    if not 0 < size <= 64*1024*1024 or offset+compressed > len(raw):
        raise ValueError('state extent')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    buf = ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(buf, size, raw[offset:offset+compressed], compressed) != size:
        raise ValueError('state decompression')
    data = buf.raw
    marker = b'\x03\0\0\0Bus'
    if data.count(marker) != 1:
        raise ValueError('ambiguous Bus marker')
    start = data.index(marker)+71
    ram = data[start:start+8388608]
    if len(ram) != 8388608:
        raise ValueError('8MiB RAM required')
    return ram


def inspect(inputs):
    for key, expected in IDENTITIES.items():
        if digest(inputs[key]) != expected:
            raise ValueError('input identity mismatch: '+key)
    ss = unpack_tsr(inputs['ss_tsr'])
    ss_table = relative(ss, relative(ss, 0, 23, '>'), 36, '>')
    ram = state_ram(inputs['ps_state'])
    ps_root = struct.unpack_from('<I', ram, 0x1ead0)[0] & 0x1fffffff
    ps_table = relative(ram, ps_root, 36, '<')
    exe = inputs['ps_exe']
    load = struct.unpack_from('<I', exe, 0x18)[0]
    def ps_offset(address):
        result = address-load+0x800
        if not 0 <= result < len(exe):
            raise ValueError('PS executable address')
        return result
    ss_records = inputs['ss_exe'][0x3d67c:0x3d67c+59]
    if len(ss_records) != 59 or max(ss_records) >= 65:
        raise ValueError('SS sound-test table')
    from reconstruct_preview08_probe import SHORT42_PAIRS, REFUSED_RECORDS
    rows = []
    for index in range(53):
        cue, label = exe[ps_offset(0x8012ca74)+index*2:ps_offset(0x8012ca74)+index*2+2]
        archive = exe[ps_offset(0x80127164)+cue]
        ss_index = label-88
        if not 0 <= ss_index < len(ss_records):
            raise ValueError('title outside SS sound-test labels')
        ps_title = title(ram, relative(ram, ps_table, label, '<'))
        ss_title = title(ss, relative(ss, ss_table, label, '>'))
        record = ss_records[ss_index]
        equal = ps_title == ss_title
        existing = SHORT42_PAIRS.get(archive)
        if existing is not None and (not equal or existing != record):
            raise ValueError('existing main-menu route contradicts title evidence')
        rows.append(dict(sound_test=index+1, ps_archive=archive, label=label,
                         ss_sound_test=ss_index+1, ss_record=record, title_equal=equal,
                         ps_title_sha256=digest(ps_title), ss_title_sha256=digest(ss_title),
                         current_ss_record=existing,
                         disposition=('existing' if existing is not None else
                                      'title_mismatch' if not equal else
                                      'dsp_refused' if record in REFUSED_RECORDS else 'add_candidate')))
    return dict(status='STATIC_MENU_TITLE_CORRESPONDENCE_NOT_AUDIO_ACCEPTANCE',
                inputs_sha256=IDENTITIES, ss_resource_bytes=len(ss), ss_resource_sha256=digest(ss),
                ss_title_table_offset=ss_table, ps_title_table_ram=ps_table,
                evidence=dict(ss_selection_table='0x0604167c: 59 bytes',
                              ss_title_code='0x060415ec..0x06041620: selected index + 88, TSR[23][36]',
                              ss_play_code='0x060416b8..0x06041752: table[selected] -> 0x060cac1e',
                              ps_selection_table='0x8012ca74: 53 cue/label pairs',
                              ps_archive_table='0x80127164', ps_title_code='0x800e386c, resource[36][label]'),
                matched_titles=sum(row['title_equal'] for row in rows), rows=rows,
                limits=['Title and menu correspondence is independent of audio similarity; it does not establish fidelity.',
                        'SS request IDs match all 41 existing main-menu mappings; no Saturn GUI runtime test was performed.',
                        'PS No.12 has a different title and is excluded from additions.',
                        'Extended PS menu entries 54..60 are outside this title comparison.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in IDENTITIES:
        parser.add_argument('--'+key.replace('_','-'), type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = inspect({key: getattr(args,key).read_bytes() for key in IDENTITIES})
    args.out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(matched=result['matched_titles'], additions=[r for r in result['rows'] if r['disposition']=='add_candidate']), indent=2))

if __name__ == '__main__':
    main()
