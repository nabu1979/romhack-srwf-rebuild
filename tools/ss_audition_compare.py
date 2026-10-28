#!/usr/bin/env python3
"""Private converted-ADPCM audition, NOT emulator/game capture. Self-authored."""
import argparse,json,hashlib,math,wave,struct
from pathlib import Path
import numpy as np
from spu_adpcm import decode_block
from spu_loop_resample import resample_loop
from pack_trial_score import load_package
from ss_control_analysis import microseconds,driver_v220_velocity,driver_v220_total_level,midi_pan_to_scsp,pan_gains
FS=44100;SECONDS=60

def main():
 args=argparse.ArgumentParser();args.add_argument('--mode',choices=['adpcm','resampled_pcm','original_pcm'],required=True);mode=args.parse_args().mode
 root=Path('srwf-work');pkg=root/'private/converted_mio_trial';build,ev,ins=load_package(pkg,(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes());blob=(pkg/'samples.adpcm').read_bytes();sem=json.loads((root/'private/ss_control_semantics.json').read_text());envelopes=json.loads((root/'private/ss_envelope_plan.json').read_text());snaps={n['event_order']:n for n in sem['note_snapshots']};envs={n['event_order']:n for n in envelopes['notes']};samples={};sm={s['sample_id']:s for s in ins['samples']}
 for sid,s in sm.items():
  data=blob[s['bank_offset']:s['bank_offset']+s['adpcm_size']];hist=(0,0);pcm=[]
  for off in range(0,len(data),16):block,hist=decode_block(data[off:off+16],hist);pcm.extend(block)
  samples[sid]=np.array(pcm,dtype=np.float64)/32768
 if mode!='adpcm':
  raw=(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes();tone_start=struct.unpack_from('>I',raw,31*16)[0]
  for sid,s in sm.items():
   offset,bits,count,loop_start,loop_mode=s['source_geometry'];dtype='i1' if bits==8 else '>i2';original=np.frombuffer(raw[tone_start+offset:tone_start+offset+count*bits//8],dtype=dtype).astype(np.float64)*(256 if bits==8 else 1)
   if mode=='resampled_pcm':
    if loop_mode=='forward':target=np.rint(resample_loop(original.tolist(),s['resample_plan']))
    else:target=np.pad(original,(0,s['encoding_plan']['padded_frames']+28-len(original)))
    samples[sid]=target/32768
   else:samples[sid]=original/32768
 sec=lambda tick:float(microseconds(tick,ev['tempos'],ev['ppqn']))/1e6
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
  s=sm[e['sample_id']];pcm=samples[e['sample_id']];n=snaps[e['event_order']];ref=envs[e['event_order']]['reference_timing'];gate=sec(e['tick']+e['duration'])-sec(e['tick']);release=ref['release_minus60db_s'] or 0;stop=min(SECONDS,start+gate+release);a=round(start*FS);b=min(len(mix),round(stop*FS));count=b-a
  if count<=0:continue
  t=np.arange(count)/FS;pitch=np.empty(count);left=np.empty(count);right=np.empty(count);mod=np.zeros(count);lfo=n['hardware_lfo'];wheel=bool(next(r for r in sem['regions'] if r['program']==e['program'] and r['region_offset']==n['region_offset'])['driver_flags']['hardware_lfo_modulation_wheel_gate']);mod_on=not wheel
  relevant=[c for c in controls[e['channel']] if (c[0],c[2],c[1])>(start,repeat,e['event_order']) and c[0]<stop];pos=0
  def fill(lo,hi):
   vel=n['velocity_table_output'];tl=driver_v220_total_level(vel,n['total_level'],n['volume_bias'],state['combined'])['scsp_total_level'];db=sum(w for bit,w in enumerate([.4,.8,1.5,3,6,12,24,48]) if tl&(1<<bit));gain=10**(-db/20);direct=n['routing']['direct_level'];gain*=0 if direct==0 else 10**(-[0,36,30,24,18,12,6,0][direct]/20)
   pan=n['routing']['direct_pan'] if state['pan'] is None else midi_pan_to_scsp(state['pan']);l,r=pan_gains(pan);left[lo:hi]=gain*l;right[lo:hi]=gain*r;pitch[lo:hi]=round(e['spu_pitch_register']*2**(((state['bend']-64)*12/64)/12))/4096;mod[lo:hi]=mod_on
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
  if mode=='original_pcm':pitch/=s['resample_plan'].get('pitch_compensation_ratio',1)
  position=np.cumsum(pitch)-pitch
  if mode=='original_pcm':
   if s['source_geometry'][4]=='forward':
    lo=s['source_geometry'][3];hi=len(pcm);position=np.where(position>=hi,lo+(position-lo)%(hi-lo),position)
  elif s['loop_relative_byte_offset'] is not None:
   lo=s['loop_relative_byte_offset']//16*28;hi=len(pcm);position=np.where(position>=hi,lo+(position-lo)%(hi-lo),position)
  signal=np.interp(position,np.arange(len(pcm)),pcm,left=0,right=0)
  attack=ref['attack_complete_s'] or 0;decay=ref['decay_minus20db_s'];eg=np.minimum(1023.,383+640*t/attack) if attack else np.full(count,1023.)
  if decay:eg-=np.maximum(t-attack,0)*20/decay*32/3
  at_off=max(0,min(1023,383+640*gate/attack)) if attack and gate<attack else max(0,1023-(max(gate-attack,0)*20/decay*32/3 if decay else 0))
  if release:eg=np.where(t>=gate,at_off-(t-gate)*60/release*32/3,eg)
  amp=np.where(t<min(attack,gate),np.clip(eg/1023,0,1),10**((np.clip(eg,0,1023)-1023)*3/32/20));amp=np.where(eg<=0,0,amp)
  sig=signal*amp*amp_lfo;mix[a:b,0]+=sig*left;mix[a:b,1]+=sig*right;rendered+=1
 np.save(root/f'private/audit_mix_{mode}.npy',mix.astype(np.float32))
 peak=float(np.max(np.abs(mix)));scale=.85/peak;mix*=scale;mix[-FS:]*=np.linspace(1,0,FS)[:,None];pcm=np.clip(np.rint(mix*32767),-32768,32767).astype('<i2')
 out=root/f'private/audit_mix_{mode}.wav'
 with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(FS);w.writeframes(pcm.tobytes())
 meta=dict(status='PRIVATE_IDENTICAL_RENDERER_COMPARISON',comparison_mode=mode,source_build_manifest_sha256=hashlib.sha256((pkg/'build_manifest.json').read_bytes()).hexdigest(),adpcm_sha256=hashlib.sha256(blob).hexdigest(),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),seconds=SECONDS,bytes=out.stat().st_size,sample_rate=FS,notes_rendered=rendered,sequence_loop_time_s=end,loop_return_time_s=loop,global_normalization=scale,peak_before_normalization=peak,scope=['All21 samples decoded from actual converted PS1 ADPCM; no originalPCM used for sound','Current source velocity/TL law and live CC7/10/11,bend; CC1actualbit6 gate existingvoices','First traversal plus repeated loopbody with persistent channel control state','Envelope uses explicitly approximate SCSP reference-rate model, NOT fittedSPU ADSR','HardwareLFO waves/depths approximated with common globalphase; not originalhardwarephase','Linear interpolation, not SPUGaussian','No DSP/reverb; unlimited host voices/no originalorPS1allocation stealing','Globalpeaknormalized and1s finalfade; notgame-ready performance or fidelity approval'])
 out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
