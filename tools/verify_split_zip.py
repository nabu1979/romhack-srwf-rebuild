#!/usr/bin/env python3
"""Read a split ZIP in volume order and report entry sizes and SHA-256 hashes."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('volumes', type=Path, nargs='+', help='ordered .z01, .z02, ..., .zip paths')
    args = p.parse_args()
    lib = ctypes.CDLL('libarchive.so.13')
    lib.archive_read_new.restype = ctypes.c_void_p
    for name in ('archive_read_support_format_zip', 'archive_read_support_filter_all',
                 'archive_read_free', 'archive_read_close'):
        getattr(lib, name).argtypes = [ctypes.c_void_p]
    lib.archive_read_open_filenames.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p), ctypes.c_size_t]
    lib.archive_read_next_header.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    lib.archive_entry_pathname.argtypes = [ctypes.c_void_p]
    lib.archive_entry_pathname.restype = ctypes.c_char_p
    lib.archive_read_data.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    lib.archive_read_data.restype = ctypes.c_ssize_t
    lib.archive_error_string.argtypes = [ctypes.c_void_p]
    lib.archive_error_string.restype = ctypes.c_char_p
    archive = lib.archive_read_new()
    if not archive:
        raise RuntimeError('cannot allocate libarchive reader')
    entries = []
    try:
        if lib.archive_read_support_format_zip(archive) != 0 or lib.archive_read_support_filter_all(archive) != 0:
            raise RuntimeError('cannot initialize ZIP reader')
        paths = [str(path.resolve(strict=True)).encode() for path in args.volumes]
        filenames = (ctypes.c_char_p * (len(paths) + 1))(*paths, None)
        if lib.archive_read_open_filenames(archive, filenames, 1024 * 1024) != 0:
            raise RuntimeError(lib.archive_error_string(archive).decode())
        entry = ctypes.c_void_p()
        while True:
            status = lib.archive_read_next_header(archive, ctypes.byref(entry))
            if status == 1:  # ARCHIVE_EOF
                break
            if status != 0:
                raise RuntimeError(lib.archive_error_string(archive).decode())
            name = lib.archive_entry_pathname(entry).decode('utf-8')
            digest, size, buf = hashlib.sha256(), 0, ctypes.create_string_buffer(1024 * 1024)
            while True:
                n = lib.archive_read_data(archive, buf, len(buf))
                if n == 0:
                    break
                if n < 0:
                    raise RuntimeError(lib.archive_error_string(archive).decode())
                digest.update(buf.raw[:n])
                size += n
            entries.append({'name': name, 'bytes': size, 'sha256': digest.hexdigest()})
        if not entries:
            raise ValueError('empty ZIP')
        print(json.dumps({'status': 'SPLIT_ZIP_READBACK', 'entries': entries}, indent=2))
    finally:
        lib.archive_read_close(archive)
        lib.archive_read_free(archive)


if __name__ == '__main__':
    main()
