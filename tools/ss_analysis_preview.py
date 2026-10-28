#!/usr/bin/env python3
"""Private approximate identity audition ONLY. Not SCSP emulation or PS1 output.
Self-authored numpy/wave renderer of supplied original PCM with note metadata.
"""
import argparse,json,wave,hashlib,math
from pathlib import Path
import numpy as np

def tick_seconds(t,tempos,ppqn):
 elapsed=0.;at=0;tempo=500000
 for entry in tempos:
  event_at=at
  if t<event_at:return elapsed # unreachable with accumulated deltas below
  tempo=entry['microseconds_per_quarter'];nxt=event_at+entry['delta_ticks']
  elapsed+=(min(t,nxt)-event_at)*tempo/(ppqn*1e6)
  if t<=nxt:return elapsed
  at=nxt
 return elapsed+(t-at)*tempo/(ppqn*1e6)

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));p.add_argument('--record',type=int,default=31);p.add_argument('--seconds',type=float,default=25);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.root
 seq=json.loads((root/'private/ss_sequence_fingerprints.json').read_text())['records'][a.record]
 bank=json.loads((root/'private/ss_tone_geometry.json').read_text())['records'][a.record]
 inv=json.loads((root/'private/ss_bgm_structural_inventory.json').read_text())['records'][a.record]
 if seq['status'] not in ['validated_first_loop','validated_end']:raise ValueError('unvalidated sequence')
 raw=(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes();ppqn=seq['ppqn'];tempos=inv['songs'][0]['tempos']
 # Tempo integration tests include a tempo change at tick480.
 assert abs(tick_seconds(960,[dict(delta_ticks=480,microseconds_per_quarter=500000),dict(delta_ticks=480,microseconds_per_quarter=1000000)],480)-1.5)<1e-9
 rate=44100;mix=np.zeros((round(a.seconds*rate),2),np.float64);rendered=0;unresolved=[];cache={}
 for note in seq['notes']:
  start=tick_seconds(note['tick'],tempos,ppqn);stop=tick_seconds(note['tick']+note['duration'],tempos,ppqn)
  if start>=a.seconds or note['velocity']==0:continue
  if note['bank']!=0 or note['program']>=len(bank['instruments']):raise ValueError('unresolved instrument')
  ins=bank['instruments'][note['program']]
  regions=[r for r in ins['regions'] if r['valid'] and r['key_low']<=note['key']<=r['key_high']]
  if len(regions)!=1:raise ValueError(f'ambiguous region count {len(regions)}')
  r=regions[0]
  if r['loop_mode'] not in ['off','forward']:raise ValueError('unsupported audition loop mode')
  sk=(r['sample_relative_offset'],r['pcm_bits'],r['pcm_frames'])
  if sk not in cache:
   off=bank['tone_offset']+sk[0];size=r['pcm_bytes'];dtype='i1' if sk[1]==8 else '>i2'
   cache[sk]=np.frombuffer(raw[off:off+size],dtype=dtype).astype(np.float64)/(128 if sk[1]==8 else 32768)
  pcm=cache[sk];release=.04;attack=.004
  n0=round(start*rate);n1=min(len(mix),round((stop+release)*rate));count=n1-n0
  if count<=0:continue
  seconds=np.arange(count)/rate;step=2**((note['key']-r['unity_key']+r['fine_tune_cents']/100)/12);position=np.arange(count)*step
  if r['loop_mode']=='forward':
   lo=r['loop_start_frames'];hi=r['pcm_frames'];length=hi-lo
   if length<=0:raise ValueError('empty loop')
   position=np.where(position>=hi,lo+(position-lo)%length,position)
  signal=np.interp(position,np.arange(len(pcm)),pcm,left=0,right=0)
  # Deliberately simple audition envelope; real SCSP ADSR/keyscaling not emulated.
  gate=max(0.,stop-start);env=np.minimum(1.,seconds/attack)*np.clip((gate+release-seconds)/release,0,1)
  gain=note['velocity']/127 * 10**(-r['total_level']*.37529/20)
  direct=r['direct_level'];gain*=0 if direct==0 else 10**(-[0,36,30,24,18,12,6,0][direct]/20)
  pan=r['direct_pan'];atten=0 if pan&15==15 else 10**(-3*(pan&15)/20)
  left,right=(1,atten) if pan>=16 else (atten,1)
  mix[n0:n1,0]+=signal*env*gain*left;mix[n0:n1,1]+=signal*env*gain*right;rendered+=1
 peak=float(np.max(np.abs(mix)))
 if not peak:raise ValueError('silent render')
 mix*=.85/peak
 # Edge fades prevent cut boundary clicks only.
 fade=min(2205,len(mix));mix[-fade:]*=np.linspace(1,0,fade)[:,None]
 data=np.clip(mix*32767,-32768,32767).astype('<i2').tobytes();a.output.parent.mkdir(parents=True,exist_ok=True)
 with wave.open(str(a.output),'wb') as out:out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate);out.writeframes(data)
 meta=dict(archive_record_index=a.record,title=None,purpose='approximate identity audition; NOT original SCSP fidelity; NOT PS1 driver output',seconds=a.seconds,sample_rate=rate,notes_rendered=rendered,peak_before_normalization=peak,output_sha256=hashlib.sha256(a.output.read_bytes()).hexdigest(),assumptions=['Original PCM only; 44100 nominal frame rate adjusted by region root key/fine tuning','Piecewise tempo integration from original tempo records','Forward loops use exact PCM frame boundaries; linear interpolation','Simple 4ms attack/40ms release, not SCSP ADSR/key-rate-scale','Raw velocity scaling and approximate TL/direct gain/pan; velocity table not emulated','DSP/reverb/LFO/portamento/bend/sustain/controller automation not rendered','Single first traversal, no loop carry; globally peak-normalized'])
 a.output.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
if __name__=='__main__':main()
