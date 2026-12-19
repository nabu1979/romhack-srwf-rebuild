#!/usr/bin/env python3
"""Small scalar EG model for this trial's approved native reference, not hardware.
Provenance: pinned ssfplay a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d,
mednafen/src/ss/scsp.inc:1006-1065,1470-1503,1641-1659.
Scope: D1R=DL=HOLD=LPSLNK=0. No synthesis, scheduler, DSP, or allocator.
"""
import numpy as np

def key_scale(pitch,krs):
    if not 0<=krs<=15 or not 0<=pitch<=65535:raise ValueError('register bound')
    octave=((pitch>>11&15)^8)-8
    return 0 if krs==15 else min(15,max(0,krs+octave))

def attenuation_gain(level):
    level=np.clip(np.asarray(level,dtype=np.int64),0,1023)
    return ((level&63)^127)/np.exp2((level>>6)+7)

def advance(level,raw,scale,attack,sample_clock):
    if not 0<=raw<=31:raise ValueError('rate')
    rate=min(31,raw+scale);shift_clock=(24-min(24,rate))//2
    alternate=int(rate<24 and rate%2)
    edge=(sample_clock^(sample_clock-1))&(sample_clock^1)
    enabled=((edge|(edge>>alternate))>>(shift_clock+alternate))&bool(raw)
    if attack and raw+scale>=32:enabled=False
    if enabled:
        top=max(24,min(30,rate));shift=(32-top)//2+(top&1&(sample_clock>>(shift_clock+1)))
        level=min(1023,max(0,level+((~level if attack else 16)>>shift)))
    return level

def curve(env,pitch,frames,gate_frames,start_clock=0,total_level=0):
    """Return attenuation/gain; keyon is first sample, keyoff at gate_frames.
    Caller supplies global sample phase when known; zero is an explicit model
    assumption. Gain includes TL in same attenuation domain, not multiplied dB.
    """
    if frames<0 or not 0<=gate_frames<=frames or not 0<=total_level<=255:raise ValueError('bounds')
    if env['hold'] or env['loop_start_link'] or env['decay1'] or env['decay_level']:raise ValueError('unsupported topology')
    scale=key_scale(pitch,env['key_rate_scale']);level=0 if env['attack']+scale>=32 else 640;phase=0
    levels=np.empty(frames,dtype=np.uint16)
    for i in range(frames):
        # Native runs EG before key-on/off, then applies the key transition.
        if i:
            before=level
            raw=[env['attack'],0,env['decay2'],env['release']][phase]
            level=advance(level,raw,scale,phase==0,start_clock+i)
            if phase==0 and before==0:phase=1
            elif phase==1 and before>>5==0:phase=2
        if i==gate_frames:phase=3
        levels[i]=level
    return levels,attenuation_gain(levels.astype(np.int64)+4*total_level)

def pan_gains(pan):
    if not 0<=pan<=31:raise ValueError('pan')
    base=16384;quiet=base>>(pan%16//2)
    if pan&1:quiet-=quiet>>2
    if pan%16==15:quiet=0
    return (1.,quiet/base) if pan&16 else (quiet/base,1.)

# Worst clock spacing and smallest positive attenuation increment, independent
# of the global sample phase. Conservative to full attenuation 1023, even though
# the core can suppress waveform fetch once attenuation reaches 0x3c0.
from functools import lru_cache
@lru_cache(maxsize=512)
def worst_release_frames(pitch,krs,release):
    if not 0<=release<=31:raise ValueError('release rate')
    if release==0:return None
    rate=min(31,release+key_scale(pitch,krs))
    wait_bits=(24-min(24,rate))//2;alternate=int(rate<24 and rate%2)
    spacing=1<<(wait_bits+alternate+1)
    top=max(24,min(30,rate));largest_shift=(32-top)//2+(top&1)
    smallest_increment=16>>largest_shift
    return ((1023+smallest_increment-1)//smallest_increment)*spacing+2

def release_bound_frames(env,pitch):
    """Safe finite tail bound; zero RR is unsupported for finite auditions."""
    result=worst_release_frames(pitch,env['key_rate_scale'],env['release'])
    if result is None:raise ValueError('zero release rate has no finite bound')
    return result
