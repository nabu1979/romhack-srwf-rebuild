#!/usr/bin/env python3
"""Replay an explicitly synthetic, hash-bound skip fixture into a private copy."""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import read_state

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('state','manifest','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--case',choices=('lethal','zero'),required=True)
    a=p.parse_args();out=a.output.resolve()
    if 'private' not in out.parts or out.exists():raise ValueError('fresh private copy required')
    recipe=json.loads(a.manifest.read_text())['fixtures'][a.case]
    raw=a.state.read_bytes()
    if sha(raw)!=recipe['source_sha256']:raise ValueError('exact fixture source required')
    data,_=read_state(raw);data=bytearray(data);start=data.index(b'\x03\0\0\0Bus')+71
    used=set()
    for patch in recipe['patches']:
        off,fmt=patch['offset'],patch['format']
        if fmt not in ('<H','<I'):raise ValueError('fixture scalar width')
        width=struct.calcsize(fmt)
        if not 0<=off<=0x800000-width or used.intersection(range(off,off+width)):raise ValueError('fixture range/overlap')
        if struct.unpack_from(fmt,data,start+off)[0]!=patch['before']:raise ValueError('fixture preimage')
        struct.pack_into(fmt,data,start+off,patch['after']);used.update(range(off,off+width))
    z=ctypes.CDLL('libzstd.so.1');z.ZSTD_compressBound.argtypes=[ctypes.c_size_t];z.ZSTD_compressBound.restype=ctypes.c_size_t
    z.ZSTD_compress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];z.ZSTD_compress.restype=ctypes.c_size_t
    dst=ctypes.create_string_buffer(z.ZSTD_compressBound(len(data)));n=z.ZSTD_compress(dst,len(dst),bytes(data),len(data),3)
    if n>=len(dst):raise ValueError('compression')
    header=bytearray(raw[:struct.unpack_from('<I',raw,212)[0]]);struct.pack_into('<I',header,204,n);result=header+dst.raw[:n]
    if sha(result)!=recipe['state_sha256']:raise ValueError('fixture output identity')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as f:f.write(result)
    out.chmod(0o600)
    print(recipe['kind']);print('sha256',sha(result))

if __name__=='__main__':main()
