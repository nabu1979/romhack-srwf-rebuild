#!/usr/bin/env python3
"""Cheap native-model timing-only ADSR fit, explicitly NOT waveform-shape fit."""
from functools import lru_cache
from ss_reference_envelope import advance,key_scale,attenuation_gain
from ss_envelope_plan import plan
FS=44100
@lru_cache(None)
def native_phase_seconds(raw,scale,attack,db=0):
 if raw==0:return None
 if attack and raw+scale>=32:return 0.
 rate=min(31,raw+scale);w=(24-min(24,rate))//2;alt=int(rate<24 and rate%2);period=1<<(w+alt+3)
 offsets=[s for s in range(period)if (((((s^(s-1))&(s^1))|(((s^(s-1))&(s^1))>>alt))>>(w+alt))&1)]
 level=640 if attack else 0;target=float(attenuation_gain(0))*10**(-db/20);cycle=0
 for _ in range(100000):
  for off in offsets:
   sample=cycle+off
   if sample==0:continue
   level=advance(level,raw,scale,attack,sample)
   if (attack and level==0)or(not attack and float(attenuation_gain(level))<=target):return sample/FS
  cycle+=period
 raise ValueError('nativephase didnotreachthreshold')
def native_timing_plan(env,pitch):
 if env['decay1'] or env['decay_level'] or env['hold'] or env['loop_start_link']:raise ValueError('unsupportedtopology')
 scale=key_scale(pitch,env['key_rate_scale']);times=dict(attack_complete_s=native_phase_seconds(env['attack'],scale,True),decay_minus20db_s=native_phase_seconds(env['decay2'],scale,False,20),release_minus60db_s=native_phase_seconds(env['release'],scale,False,60))
 return times,plan(times)
if __name__=='__main__':
 import numpy as np
 from ss_reference_envelope import curve
 env=dict(attack=16,decay1=0,decay2=6,release=18,decay_level=0,hold=False,loop_start_link=False,key_rate_scale=0)
 levels,gain=curve(env,26817,44100,22050)
 assert abs(native_phase_seconds(16,0,True)-np.flatnonzero(levels==0)[0]/44100)<1e-12
 print('native timing fast-model attack comparison passed')
