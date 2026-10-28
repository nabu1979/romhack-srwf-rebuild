"""Private, opt-in quality diagnostics. No converter/default/profile mutation.
Existing numpy/scipy only; no installation. Publish metrics, not PCM/ADPCM.
Reference is linear interpolation, NOT SCSP/SPU hardware audio equivalence.
"""
import hashlib,json,math,struct
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
from ss_analysis_tones import inspect
from spu_adpcm import encode_oneshot,decode_playback
ROOT=Path(__file__).resolve().parents[1]
SHA='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
def metrics(reference,actual):
 error=actual-reference
 rms=float(np.sqrt(np.mean(error*error)));power=float(np.mean(reference*reference))
 return dict(rmse=rms,peak=float(np.max(np.abs(error))),snr_db=None if not rms else 10*math.log10(power/(rms*rms)))
def candidate(pcm,up,down,method,ideal):
 ratio=up/down
 if not 0<ratio<1 or not 1<=ideal*ratio<=0x3fff:raise ValueError('invalid pitch-safe ratio')
 n=math.ceil(len(pcm)*ratio)
 if method=='linear':target=np.interp(np.arange(n)/ratio,np.arange(len(pcm)),pcm,right=0)
 elif method=='polyphase':target=resample_poly(pcm,up,down,window=('kaiser',5.0),padtype='constant')
 else:raise ValueError('method')
 rounded=np.rint(target)
 if rounded.min() < -32768 or rounded.max()>32767:raise ValueError('resampler clipping; no implicit gain change')
 data,plan=encode_oneshot([int(x)for x in rounded],400000)
 decoded=np.array(decode_playback(data,plan['padded_frames']+56),dtype=float)
 pitch=math.floor(ideal*ratio+.5);frames=math.ceil(len(pcm)/(ideal/4096))
 t=np.arange(frames,dtype=float)
 ref=np.interp(t*ideal/4096,np.arange(len(pcm)),pcm,right=0)
 render=np.interp(t*pitch/4096,np.arange(len(decoded)),decoded,right=0)
 return dict(ratio=[up,down],method=method,source_frames=len(pcm),derived_frames=len(target),extra_adpcm_bytes=len(data),pitch_register=pitch,pitch_error_cents=1200*math.log2(pitch/(ideal*ratio)),derived_nyquist_fraction_source_rate=.5*ratio,source_cutoff_hz_if_44100=22050*ratio,adpcm_error_vs_derived=metrics(rounded,decoded[:len(rounded)]),linear_reference_comparison=metrics(ref,render),derived_adpcm_sha256=hashlib.sha256(data).hexdigest())
def main():
 raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('source revision')
 t,s,_,_=struct.unpack_from('>4I',raw,7*16);tone=raw[t:s];bank=inspect(tone)
 r=bank['instruments'][10]['regions'][0]
 if (r['sample_relative_offset'],r['pcm_frames'],r['pcm_bits'],r['unity_key'],r['loop_mode'])!=(151832,7359,8,72,'off'):raise ValueError('region identity')
 pcm=np.array([x[0]*256 for x in struct.iter_unpack('b',tone[r['sample_relative_offset']:r['sample_relative_offset']+r['pcm_frames']])],dtype=float)
 ideal=4096*2**((100-72)/12)
 rows=[candidate(pcm,u,d,m,ideal)for u,d in ((3,4),(1,2))for m in ('linear','polyphase')]
 energy=np.abs(np.fft.rfft(pcm))**2;freq=np.fft.rfftfreq(len(pcm));total=float(energy.sum())
 report=dict(source_sha256=SHA,record=7,title_identity='unconfirmed',source_program=10,region=13,sample=13,affected_note_onsets=4,affected_key=100,all_region_note_onsets=40,other_36_notes_must_remain_original=True,ideal_pitch_register=ideal,spu_max_register=16383,source_spectral_energy_fraction_above_cutoff={str(c):float(energy[freq>c].sum()/total)for c in (.25,.375)},candidates=rows,decision='pending user quality choice; no candidate selected or integrated',limits=['Linear reference omits SCSP interpolation, envelope, LFO, DSP and SPU Gaussian interpolation. SNR is diagnostic, not listening-quality ranking.','Polyphase anti-alias filtering changes spectral content; linear resampling can alias. Neither is exact hardware equivalence.','Derived sample must be limited to affected high-key region; other 36 onsets remain byte-identical by integration requirement, not by an integrated build test.','Extra bytes exclude native tone/key-range split and bank placement. No source sample is replaced.','All numeric candidates are local investigation only. No media/audio upload or user audition request.'])
 (ROOT/'manifests/high-pitch-options.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
