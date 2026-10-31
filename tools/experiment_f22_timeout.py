#!/usr/bin/env python3
"""Create private, retimed F22 save-state copies for a timeout experiment.

These states are synthetic and must not be treated as a fix or distributed.
Their only differences are the timeout instruction and a retimed read start.
"""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path
from inspect_f22_freeze_state import STATE_SHA


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state', type=Path, required=True)
    p.add_argument('--private-output-dir', type=Path, required=True)
    args = p.parse_args()
    raw = args.state.read_bytes()
    if hashlib.sha256(raw).hexdigest() != STATE_SHA or raw[:8] != b'DUCCR\0\0\0':
        raise ValueError('unexpected user state')
    ctype, compressed, size, offset = struct.unpack_from('<4I', raw, 200)
    if ctype != 2 or size > 32 * 1024 * 1024 or offset + compressed != len(raw):
        raise ValueError('unexpected state compression')
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    source, target = ctypes.create_string_buffer(raw[offset:]), ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(target, size, source, compressed) != size:
        raise ValueError('decompression failed')
    data = bytearray(target.raw)
    marker = b'\x03\0\0\0Bus'
    bus = data.find(marker)
    if bus < 0 or data.count(marker) != 1 or struct.unpack_from('<I', data, bus + 7)[0] != 0x800000:
        raise ValueError('8 MiB RAM marker mismatch')
    ram = bus + 71
    if (struct.unpack_from('<I', data, ram + 0x106898)[0],
        struct.unpack_from('<I', data, ram + 0x12eba4)[0],
        struct.unpack_from('<I', data, ram + 0x12efe0)[0]) != (0x246304b0, 29433, 28276):
        raise ValueError('experiment preimage mismatch')
    lib.ZSTD_compressBound.argtypes = [ctypes.c_size_t]
    lib.ZSTD_compressBound.restype = ctypes.c_size_t
    lib.ZSTD_compress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    lib.ZSTD_compress.restype = ctypes.c_size_t
    lib.ZSTD_isError.argtypes = [ctypes.c_size_t]
    lib.ZSTD_isError.restype = ctypes.c_uint
    args.private_output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for timeout in (1200, 300, 60):
        path = args.private_output_dir / f'experiment-retimed-{timeout}.private.sav'
        if path.exists():
            raise ValueError('refusing to overwrite an existing private state')
        modified = data.copy()
        struct.pack_into('<I', modified, ram + 0x12efe0, 29433)
        struct.pack_into('<I', modified, ram + 0x106898, 0x24630000 + timeout)
        source = ctypes.create_string_buffer(bytes(modified))
        target = ctypes.create_string_buffer(lib.ZSTD_compressBound(size))
        length = lib.ZSTD_compress(target, len(target), source, size, 3)
        if lib.ZSTD_isError(length):
            raise ValueError('compression failed')
        header = bytearray(raw[:offset])
        struct.pack_into('<I', header, 204, length)
        output = bytes(header) + target.raw[:length]
        path.write_bytes(output)
        path.chmod(0o600)
        results.append({'timeout_frames': timeout, 'sha256': hashlib.sha256(output).hexdigest()})
    print(json.dumps({'status': 'PRIVATE_SYNTHETIC_STATES_CREATED', 'states': results,
                      'limits': ['Read start was changed in every case; this is not an uninterrupted original state.',
                                 'The timeout word differs; states are not game patches and must not be distributed.']}, indent=2))


if __name__ == '__main__':
    main()
