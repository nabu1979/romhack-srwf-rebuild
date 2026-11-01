#!/usr/bin/env python3
"""Rebuild a fixed-state diagnostic, with explicit checked preimages; not a release installer."""
from pathlib import Path
import subprocess, os, struct, json, ctypes, sys, hashlib
import argparse
from probe_f_battle_skip import STATE_SHA

def main():
    ap = argparse.ArgumentParser(description='Build fixed-state enemy Square diagnostic; not a CHD installer')
    for n in ('workspace', 'state', 'out'):
        ap.add_argument('--' + n, type=Path, required=True)
    a = ap.parse_args()
    repo = Path(__file__).resolve().parents[1]
    root = a.workspace.resolve()
    out = a.out.resolve()
    if out.exists() or 'private' not in out.parts:
        raise ValueError('fresh private directory required')
    if hashlib.sha256(a.state.read_bytes()).hexdigest() != STATE_SHA:
        raise ValueError('exact REDESIGN05 prompt state required')
    out.mkdir(parents=True)
    FLAGS = ['-target', 'mipsel-freestanding', '-mcpu=mips1', '-msoft-float', '-std=c11', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-Os', '-G0', '-mno-abicalls', '-fno-pic', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-check-zero-division', '-Wall', '-Wextra', '-Werror', '-mllvm', '-disable-mips-delay-filler']
    z = root / 'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out / 'cache'), ZIG_LOCAL_CACHE_DIR=str(out / 'local'))
    subprocess.run([str(z), 'cc', *FLAGS, '-c', str(repo / 'driver/skip/f_skip_probe.c'), '-o', str(out / 'skip.o')], env=env, check=True)
    (out / 'skip.ld').write_text('SECTIONS { . = 0x80700000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }')
    subprocess.run([str(z), 'cc', '-target', 'mipsel-freestanding', '-mcpu=mips1', '-msoft-float', '-nostdlib', '-Wl,-e,f_skip_enemy', '-Wl,-T,' + str(out / 'skip.ld'), str(out / 'skip.o'), '-o', str(out / 'skip.elf')], env=env, check=True)
    symbols = {x[2]: int(x[0], 16) for l in subprocess.check_output(['nm', '-n', str(out / 'skip.elf')], text=True).splitlines() if len((x := l.split())) == 3}
    if not not subprocess.check_output(['nm', '-u', str(out / 'skip.elf')]).strip():
        raise ValueError("Failed build check: not subprocess.check_output(['nm', '-u', str(out / 'skip.elf')]).strip()")
    e = (out / 'skip.elf').read_bytes()
    off = struct.unpack_from('<I', e, 32)[0]
    ent, n, _ = struct.unpack_from('<HHH', e, 46)
    rows = [struct.unpack_from('<10I', e, off + i * ent) for i in range(n)]
    rows = [r for r in rows if r[2] & 2 and r[5]]
    end = max((r[3] + r[5] for r in rows))
    if not 2154823680 < end < 2154889216:
        raise ValueError('Failed build check: 2154823680 < end < 2154889216')
    image = bytearray(end - 2154823680)
    for r in rows:
        if r[1] != 8:
            image[r[3] - 2154823680:r[3] - 2154823680 + r[5]] = e[r[4]:r[4] + r[5]]
    raw = a.state.read_bytes()
    _, n, size, off = struct.unpack_from('<4I', raw, 200)
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    buf = ctypes.create_string_buffer(size)
    if not lib.ZSTD_decompress(buf, size, raw[off:], n) == size:
        raise ValueError('Failed build check: lib.ZSTD_decompress(buf, size, raw[off:], n) == size')
    data = bytearray(buf.raw)
    start = data.index(b'\x03\x00\x00\x00Bus') + 71
    if not not any(data[start + 7340032:start + 7340032 + len(image)]):
        raise ValueError('Failed build check: not any(data[start + 7340032:start + 7340032 + len(image)])')
    data[start + 7340032:start + 7340032 + len(image)] = image
    patches = [(1212364, 2147913380, 'f_skip_enemy'), (1229352, 2148275028, 'f_skip_condition'), (1228316, 2148090072, 'f_skip_calculation'), (1228320, 2148095912, 'f_skip_commit')]
    for a, old, name in patches:
        if not struct.unpack_from('<I', data, start + a)[0] == old:
            raise ValueError("Failed build check: struct.unpack_from('<I', data, start + a)[0] == old")
        struct.pack_into('<I', data, start + a, symbols[name])
    lib.ZSTD_compressBound.argtypes = [ctypes.c_size_t]
    lib.ZSTD_compressBound.restype = ctypes.c_size_t
    lib.ZSTD_compress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    lib.ZSTD_compress.restype = ctypes.c_size_t
    dst = ctypes.create_string_buffer(lib.ZSTD_compressBound(size))
    l = lib.ZSTD_compress(dst, len(dst), bytes(data), size, 3)
    if not l < len(dst):
        raise ValueError('Failed build check: l < len(dst)')
    h = bytearray(raw[:off])
    struct.pack_into('<I', h, 204, l)
    (out / 'input.sav').write_bytes(h + dst.raw[:l])
    (out / 'skip.bin').write_bytes(image)
    (out / 'build.json').write_text(json.dumps(dict(symbols=symbols, bytes=len(image), sha256=hashlib.sha256(image).hexdigest(), patches=patches, source_sha256=hashlib.sha256((repo / 'driver/skip/f_skip_probe.c').read_bytes()).hexdigest(), input_state_sha256=STATE_SHA, limits=['Fixed-state injection only; no cold-boot loader or media integration.', '80700000 placement is isolated for this diagnostic; a zero span alone is not a general lifetime proof.']), indent=2))
    print(symbols)

if __name__ == "__main__":
    main()
