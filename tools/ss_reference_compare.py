#!/usr/bin/env python3
"""Local measured source-register and aligned dry/host comparison; no fidelity claim."""
import json,hashlib,wave
from pathlib import Path
import numpy as np
P=Path('srwf-work/private'); R=P/'source_reference'; FS=44100

def read(name):
 with wave.open(str(P/name)) as w:
  assert w.getframerate()==FS and w.getnchannels()==2 and w.getsampwidth()==2
  return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)/32768

def stats(a,b):
 den=float(np.sum(b*b)); scale=float(np.sum(a*b)/den) if den else 0
 err=a-scale*b
 return dict(best_fit_host_scale=scale,correlation=float(np.corrcoef(a.ravel(),b.ravel())[0,1]),scaled_error_rms=float(np.sqrt(np.mean(err*err))),reference_rms=float(np.sqrt(np.mean(a*a))),host_rms=float(np.sqrt(np.mean(b*b))))

def main():
 probe=json.loads((R/'positive_probe.json').read_text()); expected=json.loads((R/'expected_runtime_registers.json').read_text()); validations=[]
 for s in probe['snapshots']:
  d=dict(s['reads16']); active=[i for i in range(32) if d.get(0x803a+i*64,0)&8]
  if not active:continue
  for n in expected['onsets']:
   matches=[i for i in active if d.get(0x8002+i*64)==(n['channel']<<8|n['key'])]
   assert len(matches)==1
   i=matches[0]; b=0x100000+i*32
   actual=dict(sa=((d[b]&15)<<16)|d[b+2],lsa=d[b+4],lea=d[b+6],eg1=d[b+8],eg2=d[b+10],tl=d[b+12]&255,pitch=d[b+16],lfo=d[b+18],dsp_input=d[b+20],direct=d[b+22]>>8)
   diff={k:[n[k],v] for k,v in actual.items() if n[k]!=v};assert not diff
   validations.append(dict(frame=s['frame'],slot=i,channel=n['channel'],key=n['key'],values=actual,mismatches=diff))
  break
 assert len(validations)==2
 dry=read('source_reference/dry60_v2.wav');host=read('converted_mio_adpcm_audition_seamfixed_60s.wav'); original=read('audit_mix_original_pcm.wav')
 first=lambda x:int(np.flatnonzero(np.max(abs(x),axis=1)>0)[0])
 delay=first(dry)-first(host)
 out=dict(first_note_register_validation=validations,first_nonzero_frame=dict(native_dry=first(dry),host_adpcm=first(host),host_source_pcm=first(original)),initial_audio_delay_frames=delay,initial_audio_delay_seconds=delay/FS,windows=[])
 for start,end in [(0,2),(2,5),(5,10),(10,20),(20,30),(30,40),(40,44),(45,55)]:
  a=round(start*FS);b=round(end*FS)
  # Align using first nonzero sample only; do not time-warp or optimize each window.
  out['windows'].append(dict(seconds=[start,end],adpcm=stats(dry[a+delay:b+delay],host[a:b]),source_pcm=stats(dry[a+delay:b+delay],original[a:b])))
 # The isolated opening has two differently panned one-shot notes. Test small
 # per-channel timing offsets, without claiming they are an EG or codec defect.
 out['opening_source_pcm_per_channel']=[]
 for channel in range(2):
  candidates=[]
  for shift in range(-30,31):
   measured=stats(dry[delay+shift:delay+shift+2*FS,channel],original[:2*FS,channel])
   candidates.append((measured['correlation'],shift,measured))
  _,shift,measured=max(candidates,key=lambda x:x[0])
  out['opening_source_pcm_per_channel'].append(dict(channel=channel,additional_alignment_frames=shift,**measured))
 # Coarse envelope correlation estimates possible later drift, independent of waveform phase.
 # 10ms RMS stereo-energy bins, +/-100ms search around initial alignment.
 a=dry[delay:delay+59*FS];b=host[:len(a)];step=441
 env=lambda z:np.sqrt(np.mean(z[:len(z)//step*step].reshape(-1,step,2)**2,axis=(1,2)))
 ea,eb=env(a),env(b); out['envelope_lags_10ms']=[]
 for start,end in [(0,10),(10,20),(20,30),(30,40),(45,55)]:
  lo=start*100;hi=end*100; scores=[]
  for lag in range(-10,11):
   l=max(lo,0,-lag);h=min(hi,len(ea),len(eb)-lag)
   scores.append((float(np.corrcoef(ea[l:h],eb[l+lag:h+lag])[0,1]),lag))
  corr,lag=max(scores);out['envelope_lags_10ms'].append(dict(seconds=[start,end],host_index_shift_bins=lag,best_correlation=corr))
 out['limits']=['Source-driver isolated setup, not full game recording.','Host WAV independently peak-normalized; best-fit gain removes overall amplitude, not instrument balance.','First two notes are same one-shot sample, no LFO, immediate attack, D2R=0: they cannot validate slow EG or modulation.','Source PCM host retains prior interpolation seam bug; first two nonlooping notes unaffected.','Later waveform correlation is confounded by phase, tempo quantization, LFO, allocation and envelope; it is not a fidelity score.','10ms envelope lag bins are coarse estimates, not exact driver tick timing.','Per-channel opening alignment is a bounded diagnostic only, not permission to independently time-warp channels for a fidelity score.']
 out['input_sha256']={str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'positive_probe.json',R/'dry60_v2.wav',P/'converted_mio_adpcm_audition_seamfixed_60s.wav',P/'audit_mix_original_pcm.wav']}
 (R/'host_comparison.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
