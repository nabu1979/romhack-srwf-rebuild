#!/usr/bin/env python3
"""Prepare the identified private BATTLE_SKIP04 prologue state for comparison.

Retain live game/music state. Authenticate the source and the only in-flight
component return (native wait epilogue); never replace an active changed frame.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import read_state
from prepare_f_portrait_candidate import prepare

STATE_SHA='c8db08157cfcbb2d26357d8263595a8edb9e57432f437d427d6c553ccfb0a481'
CORE_SHA='982650041356ad033c09704c4de4efa58f263ac7250832c0eefb4d7be1f7c79b'

def prepare_prologue(state,source,target,music,out):
    raw=state.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=STATE_SHA:raise ValueError('identified prologue state')
    old=(source/'FCORE.bound.BIN').read_bytes();new=(target/'FCORE.bound.BIN').read_bytes()
    if hashlib.sha256(old).hexdigest()!=CORE_SHA:raise ValueError('BATTLE_SKIP04 source')
    d,r=read_state(raw);regs=struct.unpack_from('<35I',d,d.index(b'\x03\0\0\0CPU')+23)
    if regs[34]!=0x80102b04 or regs[29]!=0x801fff68:raise ValueError('native wait snapshot')
    refs=[(p,struct.unpack_from('<I',r,p)[0]) for p in range(0x1fff68,0x200000,4)
          if 0x80584000<=struct.unpack_from('<I',r,p)[0]<0x80588000]
    if refs!=[(0x1fffa8,0x80585e28)]:raise ValueError('in-flight component returns')
    lo,hi=0x80585e28-0x80200000,0x80585e48-0x80200000
    if old[lo:hi]!=new[lo:hi]:raise ValueError('active wait epilogue changed')
    return prepare(state,source,target,music,out,expected_sha=STATE_SHA)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('state','from-package','to-package','music-build','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare_prologue(a.state,a.from_package,a.to_package,a.music_build,a.out),indent=2))
