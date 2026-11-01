#!/usr/bin/env python3
"""Read allocation counters from an explicitly identified candidate state."""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path
from inspect_f_candidate_voices import inspect as inspect_voices


def inspect(raw, core, build, core_sha, build_sha):
    status = inspect_voices(raw, core, build, core_sha, build_sha)
    _, compressed, size, offset = struct.unpack_from('<4I', raw, 200)
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    buf = ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(buf, size, raw[offset:offset+compressed], compressed) != size:
        raise ValueError('decompression')
    data = buf.raw
    marker = b'\x03\0\0\0Bus'
    if data.count(marker) != 1:
        raise ValueError('ambiguous RAM marker')
    start = data.index(marker) + 71
    ram = data[start:start+8388608]
    if len(ram) != 8388608:
        raise ValueError('8MiB RAM required')
    symbols = json.loads(build)['symbols']
    def words(name, count):
        address = symbols[name] & 0x1fffffff
        if address + 4*count > len(ram):
            raise ValueError('symbol outside RAM')
        return struct.unpack_from('<' + 'I'*count, ram, address)
    calls, fallbacks, recovered, failures = words('srpk_status', 4)
    posted, taken, peak = words('srwf_main_ticks', 3)
    return dict(state_sha256=hashlib.sha256(raw).hexdigest(), core_sha256=core_sha,
                build_sha256=build_sha, player=status['player'], trial_fault=status['trial_fault'],
                allocation=dict(calls=calls, fallbacks=fallbacks, recovered=recovered, failures=failures),
                main_ticks=dict(posted=posted, taken=taken, pending=(posted-taken)&0xffffffff,
                                max_pending_since_boot=peak),
                limits=['Allocation counters are cumulative across songs, not a count of lost held notes.',
                        'A bounded fallback may steal a held voice at full capacity; zero faults is not fidelity acceptance.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('state', 'core', 'build', 'out'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--core-sha256', required=True)
    p.add_argument('--build-sha256', required=True)
    a = p.parse_args()
    result = inspect(a.state.read_bytes(), a.core.read_bytes(), a.build.read_bytes(),
                     a.core_sha256, a.build_sha256)
    with a.out.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
