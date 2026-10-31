#!/usr/bin/env python3
"""Census one private F22 savestate series; not a CPU profiler."""
import argparse
from collections import Counter
import ctypes
import hashlib
import json
from pathlib import Path
import struct
import subprocess
from inspect_f38_stale_candidate import fields

CORE = 'ef5c1ed18ed2849829a604444cf271e27f35ca9d4414229162c8117491f5cab2'
ELF = '561ae5844a990ba94157abd3e63dc81e5f472671a46e5bec1da7f351f0237973'
MANIFEST = 'b9dfeb889764a92e5c9bd7a36ccfce626fa284d9dcfcb2d5556c2e4409454818'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'elf', 'manifest', 'sample_dir', 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    a = p.parse_args()
    core, elf, manifest = a.core.read_bytes(), a.elf.read_bytes(), a.manifest.read_bytes()
    if (sha(core), sha(elf), sha(manifest)) != (CORE, ELF, MANIFEST) or a.out.exists():
        raise ValueError('input identity mismatch or output already exists')
    expected = json.loads(manifest)
    if len(expected) != 40 or sorted(expected) != [f'sample-{i:02}.sav' for i in range(40)]:
        raise ValueError('unexpected private sample manifest')
    functions = []
    for line in subprocess.check_output(['nm', '-n', '-S', str(a.elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in ('T', 't'):
            start, size = int(parts[0], 16), int(parts[1], 16)
            if size:
                functions.append((start, start + size, parts[3]))
    z = ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    z.ZSTD_decompress.restype = ctypes.c_size_t
    categories, names, steps = Counter(), Counter(), []
    for name in sorted(expected):
        raw = (a.sample_dir / name).read_bytes()
        if sha(raw) != expected[name]:
            raise ValueError('sample identity mismatch')
        player = fields(raw, core, f22=True)
        if (player['record'], player['bound'], player['fault'], player['trial_fault']) != (7, 1, 0, 0):
            raise ValueError('unexpected player state')
        steps.append(player['source_steps'])
        kind, compressed, length, offset = struct.unpack_from('<4I', raw, 200)
        if kind != 2 or length > 32 * 1024 * 1024 or offset + compressed != len(raw):
            raise ValueError('unexpected compression')
        src, dst = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(length)
        if z.ZSTD_decompress(dst, length, src, compressed) != length:
            raise ValueError('decompression failed')
        data, marker = dst.raw, b'\x03\0\0\0CPU'
        index = data.find(marker)
        if index < 0 or data.count(marker) != 1:
            raise ValueError('unexpected CPU marker')
        pc, = struct.unpack_from('<I', data, index + len(marker) + 16 + 34 * 4)
        if 0x80000000 <= pc < 0x80200000:
            categories['native_game'] += 1
            if 0x80102a80 <= pc <= 0x80102b04:
                categories['native_near_flush'] += 1
        else:
            matches = [func for lo, hi, func in functions if lo <= pc < hi]
            categories['resident' if matches else 'other'] += 1
            if matches:
                names[matches[0]] += 1
    if (categories['native_game'], categories['native_near_flush'], categories['resident'],
            names['srwf_source_tempo_step'], names['reap']) != (38, 33, 2, 1, 1):
        raise ValueError('unexpected census')
    result = {'status': 'BOUNDED_F22_SAVESTATE_PC_CENSUS_NOT_PROFILER', 'sample_count': len(steps),
              'sample_manifest_sha256': MANIFEST, 'core_sha256': CORE, 'elf_sha256': ELF,
              'categories': dict(categories), 'resident_functions': dict(names),
              'source_steps_first_last': [steps[0], steps[-1]],
              'limits': ['Savestate capture may be synchronized to emulator or guest scheduling.',
                         'PC field is one serialized state field, not a cycle count or random CPU sample.',
                         'This census cannot identify a bottleneck or support a performance optimization.',
                         'Only one PC candidate song and environment; no media or RAM is exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
