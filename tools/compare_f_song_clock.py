#!/usr/bin/env python3
"""Compare elapsed native ticks with score callbacks in authenticated F states."""
import argparse,json,struct
from pathlib import Path
from inspect_f_transition_state import inspect_transition
from inspect_f_skip_state import read_state

def compare(before,after,core,media,music):
    states=[inspect_transition(raw,core,media,music) for raw in (before,after)]
    a,b=states
    if a['music']['record']!=b['music']['record']:raise ValueError('different songs at endpoints')
    if any(not x['music']['bound'] or x['music']['fault'] or x['trial_fault'] for x in states):
        raise ValueError('bound, fault-free endpoints required')
    def delta(x,y):return (y-x)&0xffffffff
    frames=[]
    for raw in (before,after):
        _,ram=read_state(raw);frames.append(struct.unpack_from('<I',ram,0x12eba4)[0])
    steps=delta(a['music']['source_steps'],b['music']['source_steps'])
    numerator=steps*5280+b['music']['source_fraction']-a['music']['source_fraction']
    if numerator<0 or numerator%44100:raise ValueError('source callback accounting')
    callbacks=numerator//44100
    posted=delta(a['main_ticks']['posted'],b['main_ticks']['posted'])
    taken=delta(a['main_ticks']['taken'],b['main_ticks']['taken'])
    result=dict(before_sha256=a['state_sha256'],after_sha256=b['state_sha256'],record=a['music']['record'],
                vsync=delta(*frames),native_ticks=posted,consumed_ticks=taken,score_callbacks=callbacks,
                score_per_native_tick=callbacks/posted if posted else None,
                pending_before=a['main_ticks']['pending'],pending_after=b['main_ticks']['pending'])
    for key,field in (('fresh_ticks','expired_physical_ticks'),('song_clock','pre_start_ticks')):
        if key in a:result[field]=delta(a[key][field],b[key][field])
    result['limits']=['Endpoints cannot prove no pause, restart or different song between captures; use the recorded operation sequence.',
                      'Native ticks and score callbacks measure progression, not audible quality or host wall-clock speed.']
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','core','media-build','music-build'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(compare(a.before.read_bytes(),a.after.read_bytes(),a.core.read_bytes(),
        json.loads(a.media_build.read_text()),json.loads(a.music_build.read_text())),indent=2))
if __name__=='__main__':main()
