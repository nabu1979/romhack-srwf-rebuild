#!/usr/bin/env python3
"""Reproduce the paired real-route first-stage inputs from one fixed capture.

The source is the authenticated wait-only candidate's pre-enemy dialogue.
Remove its retired exploratory observer only after checking no live PC/stack
return references it. Keep live music/native state, and prepare a final copy.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from prepare_f_portrait_candidate import read,write,ramstart,prepare
from inspect_f_transition_state import inspect_transition
STATE_SHA='d16c81b5cbdc760ab2a5063d24c16e8af5c0e080021c4f23ff0afafb4a530c2c'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('state','source-package','target-package','music-build','out'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    if hashlib.sha256(a.state.read_bytes()).hexdigest()!=STATE_SHA:raise ValueError('fixed first-stage input')
    if a.out.exists() or 'private' not in a.out.resolve().parts:raise ValueError('fresh private output')
    old=json.loads((a.source_package/'build.json').read_text());core=(a.source_package/'FCORE.bound.BIN').read_bytes();music=json.loads(a.music_build.read_text())
    observed=inspect_transition(a.state.read_bytes(),core,old,music)
    if observed['bank']['pending_mask'] or observed['bank']['faults']:raise ValueError('bank state')
    h,d=read(a.state);r=ramstart(d);cpu=d.index(b'\x03\0\0\0CPU')+7+16
    sp=struct.unpack_from('<I',d,cpu+29*4)[0];pc=struct.unpack_from('<I',d,cpu+34*4)[0]
    if 0x80700000<=pc<0x80710000 or not 0x80000000<=sp<0x80200000:raise ValueError('live PC/stack')
    stack=d[r+(sp&0x7fffff):r+min((sp&0x7fffff)+8192,0x800000)]
    if any(0x80700000<=v[0]<0x80710000 for v in struct.iter_unpack('<I',stack[:len(stack)//4*4])):raise ValueError('retired probe on stack')
    d[r+0x700000:r+0x70f040]=bytes(0xf040);a.out.mkdir()
    source=a.out/'wait-only.sav';write(source,h,d)
    prepare(source,a.source_package,a.target_package,a.music_build,a.out/'candidate.sav',expected_sha=hashlib.sha256(source.read_bytes()).hexdigest())
    # Keep a possibly in-flight native wait's appended return code intact.
    # Only future calls use the restored native entry in this paired control.
    for address,before,after in old['skip']['wait_patches']:
        at=r+address-0x80000000
        if struct.unpack_from('<I',d,at)[0]!=after:raise ValueError('control preimage')
        struct.pack_into('<I',d,at,before)
    write(a.out/'control.sav',h,d)
    (a.out/'control-package').mkdir();(a.out/'control-package/FCORE.bound.BIN').write_bytes(core)
    restored={address:before for address,before,_ in old['skip']['wait_patches']}
    old['contract']['patches']=[[address,before,restored.get(address,after)]for address,before,after in old['contract']['patches']]
    old['diagnostic_override']='VSync hook disabled for paired control; same core remains resident.'
    (a.out/'control-package/build.json').write_text(json.dumps(old,indent=2))
    print(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in a.out.glob('*.sav')},indent=2))

if __name__=='__main__':main()
