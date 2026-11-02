#!/usr/bin/env python3
"""Inspect authenticated weapon-menu/MAP packet ownership; private states only.

The optional fixed-state control changes 16 header bytes, not production code.
It is an experiment to distinguish malformed GPU commands from texture loss.
"""
import argparse, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_f_transition_state import inspect_transition
from prepare_f_portrait_candidate import read, write, ramstart

USER_SHA = '0a11bbc93faa99f87100faf206f60657be5e1d45e0fc866d569a5d12eb2fc4a8'
POLYGON_SLOTS = tuple(range(0x8018fce8, 0x8018ff68, 80))

def inspect_packets(raw, package, music):
    build = json.loads((package/'build.json').read_text())
    result = inspect_transition(raw, (package/'FCORE.bound.BIN').read_bytes(), build,
                                json.loads(music.read_text()))
    _, ram = read_state(raw)
    def word(a): return struct.unpack_from('<I', ram, a-0x80000000)[0]
    result['map_packet_pointers'] = [word(0x80146904), word(0x80146908)]
    result['overlapping_headers'] = [dict(address=a, words=ram[a-0x80000000+3],
                                        opcode=ram[a-0x80000000+7]) for a in POLYGON_SLOTS]
    result['ordering_tables'] = []
    for head in (0x146e58, 0x147258):
        a=head; seen=set(); polygons=[]
        while a!=0xffffff:
            if a in seen or a&3 or not 0<=a<len(ram)-4:
                raise ValueError('invalid GPU linked list')
            seen.add(a); tag=word(a+0x80000000); n=tag>>24
            if a+4+4*n>len(ram): raise ValueError('GPU packet bounds')
            if n and 0x18fce8<=a<0x1910e8 and ram[a+7]==0x2c:
                polygons.append(dict(address=a+0x80000000, words=n))
            a=tag&0xffffff
        result['ordering_tables'].append(dict(head=head+0x80000000,
            nodes=len(seen), polygons_in_shared_menu_area=polygons))
    if build['skip'].get('display_packets'):
        lo,hi=build['skip']['private_packet_range']
        result['private_packets']=dict(start=lo,end=hi,
            sha256=hashlib.sha256(ram[lo-0x80000000:hi-0x80000000]).hexdigest())
    result['limits'].append('Shared polygon headers are invalid in the identified weapon text use, not in every native MAP mode. GPU lists are snapshots, not an instruction trace.')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('state','package','music-build'): p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--header-control',type=Path,help='fresh private copy of the exact user state; diagnostic only')
    a=p.parse_args(); raw=a.state.read_bytes()
    result=inspect_packets(raw,a.package,a.music_build)
    if a.header_control:
        if hashlib.sha256(raw).hexdigest()!=USER_SHA: raise ValueError('identified weapon state required')
        if a.header_control.exists() or 'private' not in a.header_control.resolve().parts:
            raise ValueError('fresh private control output required')
        h,d=read(a.state); base=ramstart(d); changes=[]
        for address in POLYGON_SLOTS:
            at=base+address-0x80000000
            if (d[at+3],d[at+7])!=(9,0x2c): raise ValueError('expected polygon header')
            d[at+3]=3; d[at+7]=0x75
            changes.extend([[address+3,9,3],[address+7,0x2c,0x75]])
        write(a.header_control,h,d)
        result['diagnostic_control']=dict(changes=changes,
            sha256=hashlib.sha256(a.header_control.read_bytes()).hexdigest(),
            purpose='Header-only causal control; not a release patch or a migrated game save')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
