#!/usr/bin/env python3
"""Prepare two private diagnostic listening files with ONE common gain/fade.
Original reference retains its native mixing/saturation; converted host is not
PS1 capture. Native core sound.cpp output factor27/32 is applied to host mix.
No independently normalized WAV is used as input. No time stretching/alignment.
"""
import json,wave,hashlib
from pathlib import Path
import numpy as np

def main():
 r=Path(__file__).resolve().parents[1]/'private';out=r/'listening_comparison';out.mkdir(exist_ok=True)
 with wave.open(str(r/'source_reference/reference60.wav')) as w:
  assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(44100,2,2)
  reference=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(np.float64)/32768
 host=np.load(r/'audit_mix_adpcm_native_model.npy').astype(np.float64)*(27/32)
 assert host.shape==reference.shape==(60*44100,2)
 shared_gain=.85/max(np.max(np.abs(reference)),np.max(np.abs(host)))
 result={'shared_gain':float(shared_gain),'host_native_output_coefficient':27/32,'seconds':60,'fade_seconds':1,'outputs':[], 'limits':['Original SS driver isolated core, not full game/hardware recording.','Converted ADPCM host diagnostic: no DSP, no voice limit/stealing, approximate LFO/EG phase/dispatch; not PS1 playback.','Native reference internal clipping/saturation is preserved; common gain introduces no new clipping.','No separate peak matching or time warping.']}
 for name,a in [('01_SS_original_driver_reference.wav',reference),('02_converted_corrected_model.wav',host)]:
  a=a.copy()*shared_gain;a[-44100:]*=np.linspace(1,0,44100)[:,None];assert np.max(np.abs(a))<1
  pcm=np.rint(a*32768).astype('<i2');p=out/name
  with wave.open(str(p),'wb') as w:w.setframerate(44100);w.setnchannels(2);w.setsampwidth(2);w.writeframes(pcm.tobytes())
  result['outputs'].append(dict(name=name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,peak=float(np.max(np.abs(a))),rms=float(np.sqrt(np.mean(a*a)))))
 (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
