#!/usr/bin/env python3
"""Read bounded F42 wait diagnostics without resuming or modifying a save state."""
import argparse
import ctypes
import hashlib
import json
import struct
from pathlib import Path

CORE_SHA = '3eb123e9f7b8c35c8225e4b32a790a770656494a46f1340a1325b2b7a65fdbad'
BUILD_SHA = 'ade8e46ac23269c0a68e940f165d9635bcb22119bcdc1224d4455fe5a1b13399'

def sha(data): return hashlib.sha256(data).hexdigest()

def inspect(raw, core, build):
    if sha(core) != CORE_SHA or sha(build) != BUILD_SHA:
        raise ValueError('not the published F42 core/build')
    if len(raw)<216 or raw[:4]!=b'DUCC': raise ValueError('not a DuckStation state')
    version=struct.unpack_from('<I',raw,4)[0]
    if version not in (82,92): raise ValueError('unsupported state version')
    kind, compressed, length, offset=struct.unpack_from('<4I',raw,200)
    if kind!=2 or not 0<length<=32*1024*1024 or offset<216 or offset+compressed!=len(raw):
        raise ValueError('unsupported compression geometry')
    z=ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
    z.ZSTD_decompress.restype=ctypes.c_size_t
    src=ctypes.create_string_buffer(raw[offset:]); dst=ctypes.create_string_buffer(length)
    if z.ZSTD_decompress(dst,length,src,compressed)!=length: raise ValueError('decompression failed')
    data=dst.raw; marker=b'\x03\0\0\0Bus'; bus=data.find(marker)
    if data.count(marker)!=1 or bus+71+0x800000>len(data): raise ValueError('RAM bounds')
    if struct.unpack_from('<I',data,bus+7)[0]!=0x800000: raise ValueError('requires 8 MiB RAM')
    ram=data[bus+71:bus+71+0x800000]
    for off in (0x1000,0x10000,0x20000,0x40000,0x60000):
        if ram[0x200000+off:0x200000+off+4096]!=core[off:off+4096]: raise ValueError('code mismatch')
    def at(addr,fmt='<I'):
        off=addr&0x1fffffff
        if off+struct.calcsize(fmt)>len(ram): raise ValueError('address bounds')
        return struct.unpack_from(fmt,ram,off)
    cpu_marker=b'\x03\0\0\0CPU'
    if data.count(cpu_marker)!=1: raise ValueError('CPU marker mismatch')
    cpu_offset=data.index(cpu_marker)+len(cpu_marker)+16+34*4
    cpu_words=struct.unpack_from('<16I',data,cpu_offset)
    cpu=dict(pc=cpu_words[0],epc=cpu_words[8],status=cpu_words[10],cause=cpu_words[11])
    symbols=json.loads(build)['symbols']
    player=dict(zip(('ticks','source_steps','at_sample','source_fraction','event_budget','record','quality','initialized','bound','busy','fault'),at(symbols['status'],'<7I4B')))
    bank=dict(zip(('pending_mask','poison_mask','flush_serial','polls','free_calls','completed','faults'),at(symbols['rbg_diagnostics'],'<7I')))
    bank['producer_fault']=at(symbols['rbg_diagnostics']+157,'<B')[0]
    handle=at(0x80145820)[0]
    native=dict(queue_count=at(0x80145969,'<B')[0],load_stage=at(0x8014596a,'<B')[0],bgm_state=at(0x8014596b,'<B')[0],load_handle=handle,vsync=at(0x8012eba4)[0],read_started=at(0x8012efe0)[0])
    if handle<8: native['load_slot_state']=at(0x801467d0+36*handle)[0]
    return dict(state_sha256=sha(raw),version=version,core_sha256=CORE_SHA,player=player,bank=bank,native=native,
                trial_fault=at(symbols['trial_fault'])[0],main_frames=at(symbols['rmp_diagnostics'])[0],cpu=cpu,
                limits=['One snapshot identifies state, not permanent non-progress or root cause.',
                        'Five code windows match; not full media or RAM integrity.',
                        'CPU interrupt-time PC and cumulative counters are not a timing profile.'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('state','core','build'): p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(inspect(a.state.read_bytes(),a.core.read_bytes(),a.build.read_bytes()),indent=2))
if __name__=='__main__': main()
