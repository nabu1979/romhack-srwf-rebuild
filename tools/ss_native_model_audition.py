#!/usr/bin/env python3
"""Converted ADPCM diagnostic with corrected source-core EG/timing; NOT PS1 capture."""
import json,hashlib,math,wave
from pathlib import Path
import numpy as np
from spu_adpcm import decode_block
from pack_trial_score import load_package
from ss_control_analysis import microseconds,driver_v220_velocity,driver_v220_total_level,midi_pan_to_scsp,pan_gains
from ss_timing_analysis import native_microseconds
from ss_reference_envelope import curve,attenuation_gain,pan_gains as native_pan_gains,release_bound_frames
FS=44100;SECONDS=60

def bend_pitch_register(root_pitch,value,range_code):
 if not 0<=value<=127 or not 0<=range_code<=13:raise ValueError('invalid bend/range')
 semitones=24 if range_code==13 else range_code
 pitch=round(root_pitch*2**(((value-64)*semitones/64)/12))
 if not 1<=pitch<=0x3fff:raise ValueError('bend exceeds SPU playable pitch range')
 return pitch

def interpolate_forward(pcm,positions,loop_start=None):
 """Linear interpolation across forward-loop seam, never zero-pad that seam."""
 if loop_start is None:return np.interp(positions,np.arange(len(pcm)),pcm,left=0,right=0)
 if not 0<=loop_start<len(pcm):raise ValueError('invalid forward loop')
 positions=np.where(positions>=len(pcm),loop_start+(positions-loop_start)%(len(pcm)-loop_start),positions)
 extended=np.concatenate((pcm,pcm[loop_start:loop_start+1]))
 return np.interp(positions,np.arange(len(extended)),extended,left=0,right=0)


def main():
 root=Path('srwf-work');pkg=root/'private/converted_mio_trial';build,ev,ins=load_package(pkg,(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes());blob=(pkg/'samples.adpcm').read_bytes();sem=json.loads((root/'private/ss_control_semantics.json').read_text());envelopes=json.loads((root/'private/ss_envelope_plan.json').read_text());snaps={n['event_order']:n for n in sem['note_snapshots']};envs={n['event_order']:n for n in envelopes['notes']};samples={};sm={s['sample_id']:s for s in ins['samples']}
 for sid,s in sm.items():
  data=blob[s['bank_offset']:s['bank_offset']+s['adpcm_size']];hist=(0,0);pcm=[]
  for off in range(0,len(data),16):block,hist=decode_block(data[off:off+16],hist);pcm.extend(block)
  samples[sid]=np.array(pcm,dtype=np.float64)/32768
 sec=lambda tick:float(native_microseconds(tick,ev['tempos'],ev['ppqn']))/1e6
 end=sec(ev['end_tick']);loop=sec(ev['loop_start_tick']);period=end-loop
 timeline=[]
 for repeat in range(2):
  shift=repeat*period
  for n in ev['notes']:
   if repeat and n['tick']<ev['loop_start_tick']:continue
   at=sec(n['tick'])+shift
   if at<SECONDS:timeline.append((at,n['event_order'],repeat,'note',n))
  for c in ev['controls_and_flow']:
   if c['type'] not in ['controller','bend'] or (repeat and c['tick']<ev['loop_start_tick']):continue
   at=sec(c['tick'])+shift
   if at<SECONDS:timeline.append((at,c['event_order'],repeat,'control',c))
 timeline.sort(key=lambda x:(x[0],x[2],x[1]));channels=[dict(volume=127,expression=127,combined=127,pan=None,bend=64) for _ in range(16)];notes=[];controls=[[] for _ in range(16)]
 for at,order,repeat,kind,e in timeline:
  state=channels[e['channel']]
  if kind=='note':notes.append((at,repeat,e,dict(state)));continue
  controls[e['channel']].append((at,order,repeat,e))
  if e['type']=='bend':state['bend']=e['value']
  elif e['controller']==7:state['volume']=e['value'];state['combined']=(state['volume']*state['expression'])>>7
  elif e['controller']==11:state['expression']=e['value'];state['combined']=(state['volume']*state['expression'])>>7
  elif e['controller']==10:state['pan']=e['value']
 mix=np.zeros((FS*SECONDS,2),dtype=np.float64);rendered=0
 for start,repeat,e,state in notes:
  s=sm[e['sample_id']];pcm=samples[e['sample_id']];n=snaps[e['event_order']];source_pitch=envs[e['event_order']]['source_pitch_register'];gate=sec(e['tick']+e['duration'])-sec(e['tick']);release=release_bound_frames(n['envelope'],source_pitch)/FS;stop=min(SECONDS,start+gate+release);a=round(start*FS);b=min(len(mix),round(stop*FS));count=b-a
  if count<=0:continue
  t=np.arange(count)/FS;pitch=np.empty(count);left=np.empty(count);right=np.empty(count);mod=np.zeros(count);total_level=np.empty(count,dtype=np.int16);lfo=n['hardware_lfo'];wheel=bool(next(r for r in sem['regions'] if r['program']==e['program'] and r['region_offset']==n['region_offset'])['driver_flags']['hardware_lfo_modulation_wheel_gate']);mod_on=not wheel
  relevant=[c for c in controls[e['channel']] if (c[0],c[2],c[1])>(start,repeat,e['event_order']) and c[0]<stop];pos=0
  def fill(lo,hi):
   vel=n['velocity_table_output'];tl=driver_v220_total_level(vel,n['total_level'],n['volume_bias'],state['combined'])['scsp_total_level'];total_level[lo:hi]=tl;direct=n['routing']['direct_level'];gain=0 if direct==0 else 2.0**(direct-7)
   pan=n['routing']['direct_pan'] if state['pan'] is None else midi_pan_to_scsp(state['pan']);l,r=native_pan_gains(pan);left[lo:hi]=gain*l;right[lo:hi]=gain*r;pitch[lo:hi]=bend_pitch_register(e['spu_pitch_register'],state['bend'],ins['instruments'][e['program']]['pitchbend_range']&127)/4096;mod[lo:hi]=mod_on
  for at,order,rpt,c in relevant:
   nxt=max(pos,min(count,round((at-start)*FS)));fill(pos,nxt);pos=nxt
   if c['type']=='bend':state['bend']=c['value']
   elif c['controller']==7:state['volume']=c['value'];state['combined']=(state['volume']*state['expression'])>>7
   elif c['controller']==11:state['expression']=c['value'];state['combined']=(state['volume']*state['expression'])>>7
   elif c['controller']==10:state['pan']=c['value']
   elif c['controller']==1 and wheel:mod_on=bool(c['value']&64)
  fill(pos,count)
  phase=((t+start)*lfo['frequency_hz'])%1
  def wave_shape(kind):
   if kind=='square':return np.where(phase<.5,-1.,1.)
   if kind=='triangle':return 1-4*np.abs(phase-.5)
   if kind=='sawtooth':return 2*phase-1
   return np.zeros(count)
  pitch*=2**(wave_shape(lfo['pitch_wave'])*lfo['pitch_depth_cents']*mod/1200)
  amp_lfo=10**(-((wave_shape(lfo['amp_wave'])+1)/2)*lfo['amp_depth_db']*mod/20)
  position=np.cumsum(pitch)-pitch
  if s['loop_relative_byte_offset'] is not None:
   lo=s['loop_relative_byte_offset']//16*28;hi=len(pcm);position=np.where(position>=hi,lo+(position-lo)%(hi-lo),position)
  signal=interpolate_forward(pcm,position,s['loop_relative_byte_offset']//16*28 if s['loop_relative_byte_offset'] is not None else None)
  levels,_=curve(n['envelope'],source_pitch,count,min(count,round(gate*FS)),start_clock=a)
  amp=attenuation_gain(levels.astype(np.int64)+4*total_level);amp=np.where(levels>=960,0,amp)
  sig=signal*amp*amp_lfo;mix[a:b,0]+=sig*left;mix[a:b,1]+=sig*right;rendered+=1
 np.save(root/'private/audit_mix_adpcm_native_model.npy',mix.astype(np.float32))
 peak=float(np.max(np.abs(mix)));scale=.85/peak;mix*=scale;mix[-FS:]*=np.linspace(1,0,FS)[:,None];pcm=np.clip(np.rint(mix*32767),-32768,32767).astype('<i2')
 out=root/'private/converted_mio_native_model_60s.wav'
 with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(FS);w.writeframes(pcm.tobytes())
 meta=dict(status='CONVERTED_ADPCM_HOST_AUDITION_NOT_PS1_CAPTURE',renderer_revision='source-core-envelope-and-steady-timer-model',source_build_manifest_sha256=hashlib.sha256((pkg/'build_manifest.json').read_bytes()).hexdigest(),adpcm_sha256=hashlib.sha256(blob).hexdigest(),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),seconds=SECONDS,bytes=out.stat().st_size,sample_rate=FS,notes_rendered=rendered,sequence_loop_time_s=end,loop_return_time_s=loop,global_normalization=scale,peak_before_normalization=peak,scope=['All21 samples decoded from actual converted PS1 ADPCM; no originalPCM used for sound','Current source velocity/TL law, combined native attenuation and pan; live CC7/10/11,bend; CC1actualbit6 gate existingvoices','Original steady-state88sample/Q8 tempo arithmetic; boundary phase, startup and serialized note dispatch still approximated','Source-core EG scalar model validated on one synthetic native probe; NOT PS1 SPU ADSR; phase and bend-dependent EG scale remain approximate','HardwareLFO waves/depths approximated with common globalphase; not originalhardwarephase','Linear interpolation, not SPUGaussian','No DSP/reverb; unlimited host voices/no originalorPS1allocation stealing','Globalpeaknormalized and1s finalfade; notgame-ready performance or fidelity approval'])
 out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
