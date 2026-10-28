#!/usr/bin/env python3
"""Bounded static-SPU ADSR feasibility for actual event400, not game fidelity."""
import json,sys
from pathlib import Path
import numpy as np
from ss_reference_envelope import curve,attenuation_gain
from ss_timing_analysis import native_microseconds
from ss_envelope_plan import spu_time
FS=44100;P=Path('srwf-work/private')
def phase(frames,initial,shift,step,decrease,exp):
 if not 0<=shift<=26:raise ValueError('unsupported shift')
 out=np.empty(frames);level=initial;counter=0;at=0
 inc=max(1,32768>>max(0,shift-11));base=((7-step)*(-1 if decrease else 1)-(1 if decrease else 0))*(1<<max(0,11-shift))
 while at<frames:
  delta=base;increment=inc
  if exp and decrease:delta=(delta*level)>>15
  if exp and not decrease and level>0x6000:
   if shift<10:delta//=4
   elif shift>=11:increment//=4
   else:delta//=2;increment//=2
  increment=max(1,increment);wait=max(1,(32768-counter+increment-1)//increment)
  end=min(frames,at+wait);out[at:end]=level/32767;at=end
  if at<frames:
   counter=(counter+wait*increment)&32767;level=max(0,min(32767,level+delta))
   if level in (0,32767):out[at:]=level/32767;break
 return out

def fit_stage(target,initial,decrease,release=False):
 result=[]
 for shift in range(27):
  for step in ([0]if release else range(4)):
   for exp in [False,True]:
    y=phase(len(target),initial,shift,step,decrease,exp)
    err=float(np.mean((y-target)**2));result.append((err,shift,step,exp,y))
 return min(result,key=lambda x:x[0])

def thresholds(y,rising=True):
 out={}
 for level in [.001,.01,.1,.5,.9]:
  ids=np.flatnonzero(y>=level if rising else y<=level)
  out[str(level)]=None if not len(ids) else float(ids[0]/FS)
 return out

def main():
 # Agreement with the existing phase-time implementation at first terminal frame.
 for shift,step,exp in [(9,3,False),(8,1,True),(11,0,True)]:
  decrease=shift==11
  y=phase(FS,32767 if decrease else 0,shift,step,decrease,exp)
  ids=np.flatnonzero(y<=.001 if decrease else y>=1)
  assert len(ids) and abs(ids[0]/FS-spu_time(shift,step,decrease,exp,60 if decrease else 0))<=1/FS
 sem=json.loads((P/'ss_control_semantics.json').read_text());n=next(v for v in sem['note_snapshots']if v['event_order']==400);e=json.loads((P/'converted_mio_trial/events.json').read_text());old=next(v for v in json.loads((P/'ss_envelope_plan.json').read_text())['notes']if v['event_order']==400);pitch=old['source_pitch_register'];gate=round(float(native_microseconds(n['tick']+n['duration'],e['tempos'],480)-native_microseconds(n['tick'],e['tempos'],480))/1e6*FS)
 tl=n['volume_plan_at_sequence_volume_128']['scsp_total_level'];levels,gains=curve(n['envelope'],pitch,gate+FS,gate,start_clock=0,total_level=tl);top=float(attenuation_gain(4*tl));ref=gains/top;attack_end=int(np.flatnonzero(levels==0)[0]);a=fit_stage(ref[:attack_end+1],0,False)
 # Optimistic attack-only bound: allow each valid attack shape an independent
 # constant gain within0.5..2, even though it may not preserve sustain loudness. A residual
 # here cannot be removed merely by changing static channel volume.
 optimistic=[]
 for sh in range(27):
  for st in range(4):
   for ex in [False,True]:
    y=phase(attack_end+1,0,sh,st,False,ex);den=float(np.dot(y,y))
    if not den:continue
    gain0=float(np.clip(np.dot(y,ref[:len(y)])/den,.5,2));err0=float(np.mean((gain0*y-ref[:len(y)])**2)**.5)
    optimistic.append((err0,sh,st,ex,gain0))
 optimistic=min(optimistic)
 # Attack candidate constrained to reach full amplitude, then SL15/Dshift15
 # near-transparent transition; sustain optimized separately against sourceD2.
 attack_frames=round(spu_time(a[1],a[2],False,a[3])*FS);sustain_target=ref[attack_end:gate]/ref[attack_end];su=fit_stage(sustain_target,32767,True)
 rel_target=ref[gate:]/ref[gate];rr=fit_stage(rel_target,32767,True,True)
 output=np.zeros(len(ref));attack=phase(min(gate,attack_frames+1),0,a[1],a[2],False,a[3]);output[:len(attack)]=attack
 decay_start=min(gate,len(attack));decay_end=min(gate,decay_start+16);output[decay_start:decay_end]=1
 if decay_end<gate:output[decay_end:gate]=phase(gate-decay_end,32759,su[1],su[2],True,su[3])
 initial=round(output[gate-1]*32767);output[gate:]=phase(len(ref)-gate,initial,rr[1],rr[2],True,rr[3]);gain=float(np.dot(output,ref)/np.dot(output,output));error=gain*output-ref
 # Score below-60dB sourcetail separately; avoid unstable log errors atzero.
 audible=ref>=.001;db=20*np.log10(np.maximum(gain*output,1e-9)/np.maximum(ref,1e-9));attack_slice=slice(0,attack_end+1)
 pack=lambda v:dict(shift=v[1],step=v[2],exponential=v[3],stage_linear_amplitude_rmse=float(v[0]**.5))
 result=dict(event_order=400,program=6,key=60,source_total_level=tl,source_peak_gain=top,gate_seconds=gate/FS,source_attack_complete_seconds=attack_end/FS,source_attack_thresholds_s=thresholds(ref[:attack_end+1]),spu_attack_thresholds_s=thresholds(gain*output[:gate]),source_relative_release_thresholds_s=thresholds(rel_target,False),spu_relative_release_thresholds_s=thresholds(output[gate:]/output[gate],False),attack=pack(a),sustain=pack(su),release=pack(rr),optimistic_attack_only_free_gain_fit=dict(rmse=optimistic[0],shift=optimistic[1],step=optimistic[2],exponential=optimistic[3],gain=optimistic[4]),static_gain_fit=gain,whole_envelope_rmse=float(np.mean(error**2)**.5),attack_rmse=float(np.mean(error[attack_slice]**2)**.5),attack_max_absolute_error=float(np.max(abs(error[attack_slice]))),source_audible_frames_target_below_minus60db=int(np.count_nonzero(audible & (gain*output<.001))),both_above_minus40db_error_db_percentiles=np.percentile(abs(db[(ref>=.01)&(gain*output>=.01)]),[50,95,100]).tolist(),adsr1=(int(a[3])<<15)|(a[1]<<10)|(a[2]<<8)|255,adsr2=(int(su[3])<<15)|(1<<14)|(su[1]<<8)|(su[2]<<6)|(int(rr[3])<<5)|rr[1],limits=['Best independent-stage amplitude-MSE candidates among shifts0..26/steps0..3/linear-or-exponential; NOT globally optimal joint ADSR fit.','Actual event400 envelope and native mean gate; oscillator/audio, CCchanges, LFO, DSP, allocator and SPUcapture excluded.','SL15,Dshift15 transition modeled with16-frame latency/8-unit decrement; source global EG phase assumed0.','Static gain is fitted envelope-only, not authorization to alter instrument balance.','Native model has a probe validation, but this SPU model still requires target-core/native-SPU validation.'],gate_proposal='One-event native-SPU ADSR diagnostic only; reject claiming envelope equivalence or superseding fulltrial bank until quantified shape deviations and target playback are reviewed.')
 (P/'spu_event400_fit.json').write_text(json.dumps(result,indent=2)+'\n');np.savez(P/'spu_event400_fit_curves.npz',source=ref,spu=output*gain);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
