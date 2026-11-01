#!/usr/bin/env python3
"""Read bounded native bank lifecycle evidence, without game memory payloads."""
import argparse, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_f_transition_state import inspect_transition

def inspect(raw, probe, image, core, media, music):
    result=inspect_transition(raw,core,media,music)
    _,ram=read_state(raw)
    if hashlib.sha256(image).hexdigest()!=probe['image_sha256']:
        raise ValueError('probe image identity')
    def span(address,size):
        if not 0x80000000<=address<=0x80800000-size:raise ValueError('RAM bounds')
        return ram[address-0x80000000:address-0x80000000+size]
    # Code ends before the trace counters. Verify every trampoline separately.
    code_end=probe['symbols']['bank_trace_count']-0x80700000
    if span(0x80700000,code_end)!=image[:code_end] or span(0x8070f000,64)!=image[0xf000:0xf040]:
        raise ValueError('live trace code')
    for address,_,after in probe['patches']:
        if span(address,len(bytes.fromhex(after)))!=bytes.fromhex(after):raise ValueError('trace hook')
    def word(address):return struct.unpack('<I',span(address,4))[0]
    def snap(w):
        flags=b''.join(struct.pack('<I',v) for v in w[1:5])
        return dict(vsync=w[0],active=list(flags),bank1_address=w[5],bank1_header=w[6],
                    pending_mask=w[7],faults=w[8],native_bank_count=w[9])
    count=word(probe['symbols']['bank_trace_count'])
    if count>64:raise ValueError('trace count')
    rows=[]
    for i in range(count):
        w=struct.unpack('<28I',span(probe['symbols']['bank_trace_rows']+112*i,112))
        if w[0] not in (1,2,3,4):raise ValueError('trace kind')
        rows.append(dict(kind=('init','open','close','open_callback')[w[0]-1],caller=w[1],
            arguments=list(w[2:5]),result=w[5],completed=bool(w[6]),before=snap(w[8:18]),after=snap(w[18:28])))
    result['bank_lifecycle']=dict(count=count,dropped=word(probe['symbols']['bank_trace_dropped']),rows=rows)
    result['limits']+=['The trace changes timing and stack layout; it is not a release image or an original-disc control.',
                       'The first 64 native lifecycle calls are recorded; dropped calls and incomplete rows must be checked.']
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('state','probe','core','media-build','music-build'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(inspect(a.state.read_bytes(),json.loads((a.probe/'build.json').read_text()),
        (a.probe/'probe.bin').read_bytes(),a.core.read_bytes(),json.loads(a.media_build.read_text()),
        json.loads(a.music_build.read_text())),indent=2))
if __name__=='__main__':main()
