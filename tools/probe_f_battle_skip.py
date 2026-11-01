#!/usr/bin/env python3
"""Bounded diagnostic: bypass F animation in a COPY of one identified prompt state.
Not a distribution patch: no Square input, numeric display or general admission.
"""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path
EXE_SHA='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
CORE_SHA='56a8134f27bbb2c5bae6e7ded02ef0e087824d7d1989f97fb94753e8fb177467'
STATE_SHA='4626251900d2bf0818fec88580200c8fbab8ad8d8a2a0c38a0b506d139c6c1a9'
def sha(b): return hashlib.sha256(b).hexdigest()
def contract(exe):
    if sha(exe)!=EXE_SHA: raise ValueError('original F executable mismatch')
    def word(a): return struct.unpack_from('<I',exe,a-0x80010000+0x800)[0]
    tables={'main':0x80127bc0,'battle':0x8012be0c,'map_effect':0x8012bf2c,'condition':0x8012c220}
    expected={0x80127bc0+0x89*4:0x800933ac,0x80127bc0+0x81*4:0x800a9374,0x80127bc0+0xd0*4:0x800c12a8,0x8012be0c+4*4:0x800940d8,0x8012be0c+5*4:0x800957a8,0x8012c220+2*4:0x800c1354}
    if any(word(a)!=v for a,v in expected.items()): raise ValueError('dispatch contract')
    before=bytes.fromhex('f0000d00'); after=bytes.fromhex('030e0000')
    if exe[0x2356:0x235a]!=before: raise ValueError('script preimage')
    # Original F0: offset is relative to 11b58. Unconditional03: 11b57.
    if 0x80011b58+13 != 0x80011b57+14: raise ValueError('branch target')
    return dict(executable_sha256=EXE_SHA,dispatch_tables={k:hex(v) for k,v in tables.items()},handlers={hex(a):hex(v) for a,v in expected.items()},branch=dict(address='0x80011b56',target='0x80011b65',before=before.hex(),after=after.hex()),calculation_script='0x80011b50',commit_script='0x80011be6',limits=['Table identity and local branch mechanics only; combat result semantics and display lifetime require runtime and further tracing.'])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    c=contract(a.exe.read_bytes());raw=a.state.read_bytes()
    if sha(raw)!=STATE_SHA or raw[:8]!=b'DUCC'+struct.pack('<I',92): raise ValueError('fixed prompt state mismatch')
    if a.output.exists() or a.report.exists() or 'private' not in a.output.parts: raise ValueError('fresh private output required')
    kind,n,size,off=struct.unpack_from('<4I',raw,200)
    if kind!=2 or size>32*1024*1024 or off+n!=len(raw): raise ValueError('state layout')
    lib=ctypes.CDLL('libzstd.so.1')
    for name in ['ZSTD_decompress','ZSTD_compress']:
        f=getattr(lib,name);f.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]+([ctypes.c_int] if name.endswith('compress') and name!='ZSTD_decompress' else []);f.restype=ctypes.c_size_t
    lib.ZSTD_compressBound.argtypes=[ctypes.c_size_t];lib.ZSTD_compressBound.restype=ctypes.c_size_t
    buf=ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(buf,size,raw[off:],n)!=size:raise ValueError('decompression')
    data=bytearray(buf.raw);mark=b'\x03\0\0\0Bus'
    if data.count(mark)!=1:raise ValueError('RAM marker')
    start=data.index(mark)+71;pos=start+0x11b56
    if data[pos:pos+4]!=bytes.fromhex(c['branch']['before']):raise ValueError('RAM preimage')
    data[pos:pos+4]=bytes.fromhex(c['branch']['after'])
    dst=ctypes.create_string_buffer(lib.ZSTD_compressBound(size));length=lib.ZSTD_compress(dst,len(dst),bytes(data),size,3)
    if length>len(dst):raise ValueError('compression')
    header=bytearray(raw[:off]);struct.pack_into('<I',header,204,length);out=bytes(header)+dst.raw[:length]
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(out);a.output.chmod(0o600)
    c.update(status='PRIVATE_DIAGNOSTIC_NOT_IMPLEMENTED_FEATURE',state_sha256=sha(raw),output_state_sha256=sha(out),basis_core_sha256=CORE_SHA)
    a.report.write_text(json.dumps(c,indent=2)+'\n')
if __name__=='__main__':main()
