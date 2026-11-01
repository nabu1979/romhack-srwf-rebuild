#!/usr/bin/env python3
"""Summarize a bounded transition probe without resuming the emulator."""
import argparse,collections,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import read_state

def analyze(raw,build,image,record):
    if hashlib.sha256(image).hexdigest()!=build['image_sha256']:raise ValueError('probe image identity')
    _,ram=read_state(raw);symbols=build['symbols'];base=0x80700000
    def at(address,fmt):
        offset=address-0x80000000
        if not 0<=offset<=len(ram)-struct.calcsize(fmt):raise ValueError('RAM bounds')
        return struct.unpack_from(fmt,ram,offset)
    size=symbols['count']-base
    if not 0<size<len(image) or ram[0x700000:0x700000+size]!=image[:size]:raise ValueError('live probe code')
    if at(build['patch'][0],'<I')[0]!=build['patch'][2]:raise ValueError('probe caller')
    if at(symbols['mode'],'<I')[0]!=build['mode']:raise ValueError('probe mode')
    if 'delegate' in symbols and at(symbols['delegate'],'<I')[0]!=build.get('delegate',0):raise ValueError('probe delegate')
    count=at(symbols['count'],'<I')[0]
    if count>2048:raise ValueError('trace capacity')
    rows=[at(symbols['rows']+32*i,'<8I') for i in range(count)]
    selected=[r for r in rows if r[3]==record]
    if not selected:raise ValueError('target record not observed')
    first=selected[0];samples=[]
    for frames in (1,10,30,60,120,600,1200,1800):
        last=next((r for r in selected if ((r[0]-first[0])&0xffffffff)>=frames),None)
        if last:
            elapsed=(last[0]-first[0])&0xffffffff;steps=(last[4]-first[4])&0xffffffff
            samples.append(dict(requested_vsync=frames,observed_vsync=elapsed,source_steps=steps,source_seconds=steps*88/44100,pending=(last[1]-last[2])&0xffffffff))
    return dict(state_sha256=hashlib.sha256(raw).hexdigest(),image_sha256=build['image_sha256'],mode=build['mode'],record=record,rows=count,trace_full=count==2048,
                source_state_sha256=build['source_state_sha256'],trace_payload_sha256=hashlib.sha256(b''.join(struct.pack('<8I',*r) for r in rows)).hexdigest(),
                first_target_vsync=first[0],vsync_until_target=(first[0]-rows[0][0])&0xffffffff,
                first_target_pending=(first[1]-first[2])&0xffffffff,
                maximum_callbacks_one_vsync=max(collections.Counter(r[0] for r in rows).values()),
                expired_physical_ticks=at(symbols['coalesced'],'<I')[0],samples=samples,
                limits=['Instrumentation has nonzero overhead; VSync/60 is a nominal conversion, not a wall-clock benchmark.',
                        'Source-step progression is not an audio capture or proof that every voice sounded.',
                        'Target start is the first observed take with that record; the native Play call precedes it.',
                        'This reader authenticates the probe image/caller only; the input state is separately hash pinned.'])

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--state',type=Path,required=True);parser.add_argument('--probe',type=Path,required=True);parser.add_argument('--record',type=int,default=38);args=parser.parse_args()
    print(json.dumps(analyze(args.state.read_bytes(),json.loads((args.probe/'build.json').read_text()),(args.probe/'probe.bin').read_bytes(),args.record),indent=2))

if __name__=='__main__':main()
