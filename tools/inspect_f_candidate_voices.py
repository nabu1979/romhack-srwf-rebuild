#!/usr/bin/env python3
"""Inspect a hash-identified candidate's native voice ownership and SPU registers."""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path
import inspect_f42_wait as reader
import inspect_duckstation_spu92 as spu

def inspect(raw, core, build, core_sha, build_sha):
    previous=reader.CORE_SHA,reader.BUILD_SHA
    reader.CORE_SHA,reader.BUILD_SHA=core_sha,build_sha
    try:
        status=reader.inspect(raw,core,build)
    finally:
        reader.CORE_SHA,reader.BUILD_SHA=previous
    registers=spu.inspect(raw)
    _,compressed,size,offset=struct.unpack_from('<4I',raw,200)
    lib=ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
    lib.ZSTD_decompress.restype=ctypes.c_size_t
    dst=ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(dst,size,raw[offset:],compressed)!=size:raise ValueError('decompression')
    data=dst.raw;marker=b'\x03\0\0\0Bus'
    if data.count(marker)!=1:raise ValueError('ambiguous Bus')
    start=data.index(marker)+71
    voices=[]
    for v in range(24):
        record=data[start+0x150a90+54*v:start+0x150a90+54*(v+1)]
        word=lambda offset:struct.unpack_from('<H',record,offset)[0]
        voices.append(dict(voice=v,allocated=record[29],owner=word(16),vab=word(24),
                           program=word(20),key=word(14),spu=registers['voices'][v]))
    return dict(core_sha256=core_sha,build_sha256=build_sha,state_sha256=hashlib.sha256(raw).hexdigest(),
                player=status['player'],bank=status['bank'],trial_fault=status['trial_fault'],voices=voices,
                limits=registers['limits']+['Native record allocated=0 may retain old program/key; not a currently owned note.',
                                          'A snapshot cannot establish which earlier note was stolen or never started.'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('state','core','build'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--core-sha256',required=True);p.add_argument('--build-sha256',required=True)
    a=p.parse_args()
    print(json.dumps(inspect(a.state.read_bytes(),a.core.read_bytes(),a.build.read_bytes(),a.core_sha256,a.build_sha256),indent=2))

if __name__=='__main__':main()
