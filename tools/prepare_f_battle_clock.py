#!/usr/bin/env python3
"""Install an authenticated append-only candidate in the fixed stage22 battle.

Preserve live music, combat state, and native resources. This is a private
state experiment, never evidence of cold boot or a replacement game save.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from prepare_f_portrait_candidate import read,write,ramstart
from inspect_f_skip_media_state import inspect_media
from assemble_f_skip_candidate import BASE_CORE_SHA
STATE_SHA='4573176b8d1a3f922655908c298ddc21db6ba64f272705c5b97d6df7a7d1a568'

def prepare(state,baseline,package,music_path,out):
    if hashlib.sha256(state.read_bytes()).hexdigest()!=STATE_SHA:raise ValueError('fixed battle input')
    if out.exists() or 'private' not in out.resolve().parts:raise ValueError('fresh private output')
    old=json.loads((baseline/'media-preparation.json').read_text())['contract']
    oldcore=(baseline/'FCORE.bound.BIN').read_bytes()
    new=json.loads((package/'build.json').read_text());core=(package/'FCORE.bound.BIN').read_bytes()
    if hashlib.sha256(oldcore).hexdigest()!=BASE_CORE_SHA or new['baseline_core_sha256']!=BASE_CORE_SHA:raise ValueError('BGM baseline')
    if hashlib.sha256(core).hexdigest()!=new['combined_core_sha256'] or len(core)>0x400000:raise ValueError('candidate identity/extent')
    music=json.loads(music_path.read_text());h,d=read(state);r=ramstart(d)
    for lo,hi in old['code_ranges']:
        if d[r+lo-0x80000000:r+hi-0x80000000]!=oldcore[lo-0x80200000:hi-0x80200000]:raise ValueError('baseline live code')
    restored=bytearray(core[:len(oldcore)])
    for a,before,_ in new['resident_patches']:struct.pack_into('<I',restored,a-0x80200000,before)
    if restored!=oldcore:raise ValueError('undeclared BGM change')
    for a,before,after in old['patches']:
        if struct.unpack_from('<I',d,r+a-0x80000000)[0]!=after:raise ValueError('baseline hook')
        struct.pack_into('<I',d,r+a-0x80000000,before)
    if new['skip']['base']!=0x80584000 or any(d[r+0x584000:r+0x200000+len(core)]):raise ValueError('append placement')
    d[r+0x584000:r+0x200000+len(core)]=core[0x384000:]
    for a,before,after in new['contract']['patches']+new['resident_patches']:
        if struct.unpack_from('<I',d,r+a-0x80000000)[0]!=before:raise ValueError('new hook preimage')
        struct.pack_into('<I',d,r+a-0x80000000,after)
    write(out,h,d)
    return inspect_media(out.read_bytes(),core,new,music)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('state','baseline','package','music-build','out'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();print(json.dumps(prepare(a.state,a.baseline,a.package,a.music_build,a.out),indent=2))
