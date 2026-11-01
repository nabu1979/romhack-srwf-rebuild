#!/usr/bin/env python3
"""Read portrait sizes, texture/CLUT hashes and bounded trace metadata.

Private pixels, compressed assets, RAM and text are never emitted. Coordinates
identify this supplied dialogue pair; this is not a general portrait detector.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import read_state

def inspect(raw,probe=None):
    data,ram=read_state(raw)
    marker=b'\x08\0\0\0GPU-VRAM'
    if data.count(marker)!=1:raise ValueError('VRAM marker')
    start=data.index(marker)+len(marker);vram=data[start:start+1024*512*2]
    if len(vram)!=1024*512*2:raise ValueError('VRAM bounds')
    def words(address,n):
        if not 0x80000000<=address<=0x80800000-4*n:raise ValueError('RAM bounds')
        return struct.unpack_from('<'+'I'*n,ram,address-0x80000000)
    sprites=[]
    for address in (0x801496f8,0x8014970c,0x80148724,0x80148738):
        at=address-0x80000000
        x,y=struct.unpack_from('<hh',ram,at+8);w,h=struct.unpack_from('<HH',ram,at+16)
        sprites.append(dict(address=address,xy=[x,y],size=[w,h]))
    texture=b''.join(vram[(y*1024+464)*2:(y*1024+474)*2] for y in range(376,416))
    palette=vram[491*2048:491*2048+32]
    result=dict(state_sha256=hashlib.sha256(raw).hexdigest(),state_version=struct.unpack_from('<I',raw,4)[0],
                sprites=sprites,window_flags=list(ram[0x1454a8:0x1454aa]),
                upper_texture_sha256=hashlib.sha256(texture).hexdigest(),upper_clut_sha256=hashlib.sha256(palette).hexdigest(),
                limits=['Fixed dialogue coordinates, not a general image validator.','Does not authenticate executable code; pair with inspect_f_transition_state.py.'])
    if probe:
        symbols=probe['symbols'];count=words(symbols['count'],1)[0];rows=[]
        for i in range(min(count,128)):
            r=words(symbols['rows']+160*i,40)
            item=dict(kind=r[0],vsync=[r[1],r[24]],arguments=list(r[2:11]),return_value=r[23],caller=r[37])
            if r[0]==2:
                header=r[13];kind=header&255;codec=(header>>8)&255
                item.update(source_kind_valid=kind in (0x50,0x70,0x44),source_codec_valid=codec in (0x58,0x5f),
                            output_size=[r[31]&65535,r[31]>>16] if r[23]!=0xffffffff else None)
            rows.append(item)
        result['trace']=dict(count=count,capacity=128,rows=rows)
        result['limits'].append('Tracing changes stack layout/timing; failure output_size may be uninitialized and must not be treated as an asset dimension.')
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--state',type=Path,required=True);ap.add_argument('--probe',type=Path)
    a=ap.parse_args();print(json.dumps(inspect(a.state.read_bytes(),json.loads(a.probe.read_text()) if a.probe else None),indent=2))

if __name__=='__main__':main()
