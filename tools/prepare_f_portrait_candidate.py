#!/usr/bin/env python3
"""Install a candidate in a private copy of the identified pre-portrait state.

This is an in-memory experiment, not a media installation or cold-boot test.
The live BGM state is retained; only idle skip-component state is reset.
"""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_f_skip_media_state import inspect_media

STATE_SHA='a6f59f13273007ed36b2f98f14d1e46e942135b7bbac156e23123903d53a826b'

def ramstart(data):
    return data.index(b'\x03\0\0\0Bus')+71

def read(path):
    raw=Path(path).read_bytes()
    data,_=read_state(raw)
    return raw[:struct.unpack_from('<I',raw,212)[0]],bytearray(data)

def write(path,header,data):
    lib=ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_compressBound.argtypes=[ctypes.c_size_t]
    lib.ZSTD_compressBound.restype=ctypes.c_size_t
    lib.ZSTD_compress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int]
    lib.ZSTD_compress.restype=ctypes.c_size_t
    buf=ctypes.create_string_buffer(lib.ZSTD_compressBound(len(data)))
    n=lib.ZSTD_compress(buf,len(buf),bytes(data),len(data),3)
    if not n<len(buf):raise ValueError('state compression')
    header=bytearray(header);struct.pack_into('<I',header,204,n)
    with Path(path).open('xb') as f:f.write(header+buf.raw[:n])

def prepare(state,source,target,music,out,expected_sha=STATE_SHA):
    raw=state.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_sha:raise ValueError('identified input state required')
    if out.exists() or 'private' not in out.resolve().parts:raise ValueError('fresh private output required')
    old=json.loads((source/'build.json').read_text())
    new=json.loads((target/'build.json').read_text())
    music=json.loads(music.read_text())
    oldcore=(source/'FCORE.bound.BIN').read_bytes();core=(target/'FCORE.bound.BIN').read_bytes()
    observation=inspect_media(raw,oldcore,old,music)
    if observation['accepted'] or observation['phase'] or observation['display']['phase']:
        raise ValueError('idle, never-accepted skip state required')
    if old['baseline_core_sha256']!=new['baseline_core_sha256'] or old['skip']['base']!=0x80584000 or new['skip']['base']!=0x80584000:
        raise ValueError('same BGM baseline and skip-component placement required')
    if hashlib.sha256(core).hexdigest()!=new['combined_core_sha256'] or len(core)!=len(oldcore):
        raise ValueError('candidate identity/extent')
    header,data=read(state);start=ramstart(data)
    # No replacement of mutable BGM globals, score position or native buffers.
    begin=0x384000;offset=0x584000
    data[start+offset:start+offset+len(core)-begin]=core[begin:]
    for key in ('contract','resident_patches'):
        before=old[key]['patches'] if key=='contract' else old[key]
        after=new[key]['patches'] if key=='contract' else new[key]
        prior={a:y for a,_,y in before}
        if not set(prior)<=set(a for a,_,_ in after):raise ValueError('removed hook is unsupported')
        for address,original,replacement in after:
            at=start+address-0x80000000
            if not start<=at<=start+0x800000-4:raise ValueError('hook address bounds')
            if struct.unpack_from('<I',data,at)[0]!=prior.get(address,original):raise ValueError('live hook preimage')
            struct.pack_into('<I',data,at,replacement)
    # The only changes below the appended component are declared hook words.
    prior_core=bytearray(oldcore[:begin]);next_core=bytearray(core[:begin])
    for report,content in ((old,prior_core),(new,next_core)):
        for address,original,_ in report['resident_patches']:
            struct.pack_into('<I',content,address-0x80200000,original)
    if prior_core!=next_core:raise ValueError('undeclared BGM core change')
    write(out,header,data)
    return inspect_media(out.read_bytes(),core,new,music)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('state','from-package','to-package','music-build','out'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    print(json.dumps(prepare(a.state,a.from_package,a.to_package,a.music_build,a.out),indent=2))

if __name__=='__main__':main()
