#!/usr/bin/env python3
"""Read the probe's receipts from a private DuckStation state; no emulator run."""
import argparse, ctypes, hashlib, json, struct
from pathlib import Path

def read_state(raw):
    if len(raw)<216 or raw[:4]!=b'DUCC' or struct.unpack_from('<I',raw,4)[0] not in (82,92):raise ValueError('DuckStation state 82 or 92 required')
    kind,n,size,off=struct.unpack_from('<4I',raw,200)
    if kind!=2 or not 0<size<=32*1024*1024 or off<216 or off+n!=len(raw):raise ValueError('state bounds')
    lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];lib.ZSTD_decompress.restype=ctypes.c_size_t
    buf=ctypes.create_string_buffer(size)
    if lib.ZSTD_decompress(buf,size,raw[off:],n)!=size:raise ValueError('state decompression')
    data=buf.raw;marker=b'\x03\0\0\0Bus'
    if data.count(marker)!=1:raise ValueError('Bus marker')
    off=data.index(marker)
    if struct.unpack_from('<I',data,off+7)[0]!=0x800000 or off+71+0x800000>len(data):raise ValueError('8MiB RAM bounds')
    return data,data[off+71:off+71+0x800000]

def inspect(raw,build):
    data,ram=read_state(raw);sym=build['symbols']
    def words(addr,n):
        if not 0x80000000<=addr<=0x80800000-4*n:raise ValueError('symbol bounds')
        return struct.unpack_from('<'+'I'*n,ram,addr-0x80000000)
    v=words(sym['f_skip'],25)
    result=dict(state_sha256=hashlib.sha256(raw).hexdigest(),state_version=struct.unpack_from('<I',raw,4)[0],image_sha256=build['sha256'],
        phase=v[0],depth=v[1],prefix=list(v[2:8]),accepted=v[8],bypassed=v[9],cancelled=v[10],calculations=v[11],commits=v[12],input_kind=v[16],commit_depth=v[17],commit_prefix=list(v[18:25]),snapshots=[])
    for i,label in enumerate(('before_calculation','after_calculation','before_commit','after_commit')):
        a=sym['f_skip_trace']-0x80000000+i*120;b=ram[a:a+120]
        if len(b)!=120:raise ValueError('trace bounds')
        valid,actors=struct.unpack_from('<II',b)
        result['snapshots'].append(dict(boundary=label,valid=valid,actors=[actors&255,(actors>>8)&255],
            hp_en=[list(struct.unpack_from('<HH',b,40+32*j+22)) for j in range(2)],
            actor_record_sha256=[hashlib.sha256(b[8+16*j:24+16*j]).hexdigest() for j in range(2)],
            unit_record_sha256=[hashlib.sha256(b[40+32*j:70+32*j]).hexdigest() for j in range(2)],
            flags_damage=[list(struct.unpack_from('<HH',b,104+8*j)) for j in range(2)]))
    if 'f_display' in sym:
        result['display']=dict(zip(('phase','ticks','seen','side','mask','delay','fault','prepared'),words(sym['f_display'],8)))
    result['renderer']=dict(callback=words(0x80147844,1)[0],signal=words(0x80146af4,1)[0],pending=ram[0x146cf8])
    result['vm_operand']=words(0x80145410,1)[0]
    cpu=b'\x03\0\0\0CPU'
    if data.count(cpu)!=1:raise ValueError('CPU marker')
    p=data.index(cpu)+7+16
    result['cpu']=dict(gp=struct.unpack_from('<I',data,p+28*4)[0],pc=struct.unpack_from('<I',data,p+34*4)[0])
    result['limits']=['A receipt is a bounded observation, not an independent correctness proof.','The supplied build report selects offsets; this reader does not authenticate live code.','CPU PC is an interrupt-time snapshot, not a timing profile.']
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--state',type=Path,required=True);ap.add_argument('--build',type=Path,required=True);a=ap.parse_args()
    print(json.dumps(inspect(a.state.read_bytes(),json.loads(a.build.read_text())),indent=2))
if __name__=='__main__':main()
