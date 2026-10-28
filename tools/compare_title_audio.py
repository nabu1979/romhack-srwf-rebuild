"""Recording/reference comparison, spectral shares not proof of missing notes.
Private WAV inputs required; no assets embedded. Uses installed NumPy/SciPy.
"""
import numpy as np,json
from scipy.io import wavfile
from scipy.signal import stft,resample_poly,correlate
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'private'
def load(p):
 r,x=wavfile.read(p)
 if r!=44100 or x.dtype!=np.int16:raise ValueError("44100Hz PCM16 required")
 x=x.astype(float)/32768
 if x.ndim==2:x=x.mean(1)
 return resample_poly(x,1,4)
def feat(x):
 f,t,z=stft(x,11025,nperseg=2048,noverlap=1497);a=np.abs(z)**2
 edges=[55,110,220,440,880,1760,3520,5513]
 b=np.array([a[(f>=lo)&(f<hi)].sum(0) for lo,hi in zip(edges[:-1],edges[1:])]);return t,b
u=load(P/'user_audio_v003/captured.wav');ut,ub=feat(u);out={}
for name,path in [('host','converted_mio_native_model_60s.wav'),('source','listening_comparison/01_SS_original_driver_reference.wav'),('source_dry','source_reference/dry60_v2.wav')]:
 x=load(P/path);t,b=feat(x)
 # envelope changes normalized per band suppress different timbre/gain
 A=np.diff(np.log(ub+1e-10),axis=1);A=np.clip(A,-3,3)
 B=np.diff(np.log(b+1e-10),axis=1);B=np.clip(B,-3,3)
 candidates=[]
 for speed in np.arange(.97,1.031,.002):
  target=np.arange(A.shape[1])*speed
  for lag in np.arange(-40,41,.1):
   idx=target+lag/(t[1]-t[0]);mask=(idx>=0)&(idx<B.shape[1]-1)
   if mask.sum()<A.shape[1]*.85:continue
   bb=np.array([np.interp(idx[mask],np.arange(B.shape[1]),q)for q in B]);aa=A[:,mask]
   c=np.sum(aa*bb)/np.sqrt(np.sum(aa*aa)*np.sum(bb*bb));candidates.append((float(c),float(speed),float(lag)))
 best=max(candidates);c,s,l=best;idx=np.arange(ub.shape[1])*s+l/(t[1]-t[0]);mask=(idx>=0)&(idx<b.shape[1]-1)
 aligned=np.array([np.interp(idx[mask],np.arange(b.shape[1]),q)for q in b]);user=ub[:,mask]
 # normalized spectral share not absolute recording volume
 ratios=10*np.log10((user.sum(1)/user.sum())/(aligned.sum(1)/aligned.sum()))
 out[name]={'alignment_envelope_cosine':c,'reference_seconds_per_user_second':s,'reference_start_seconds':l,'band_share_difference_db':ratios.tolist(),'bands_hz':[55,110,220,440,880,1760,3520,5513]}
 # Independent shift-only fits in early/late recording windows check drift.
 windows=[]
 for lo,hi in [(2,17),(32,47)]:
  ix=np.where((ut[:-1]>=lo)&(ut[:-1]<hi))[0];scores=[]
  for lag in np.arange(-.1,.701,.005):
   idx=ix+lag/(t[1]-t[0]);mask=(idx>=0)&(idx<B.shape[1]-1)
   aa=A[:,ix[mask]];bb=np.array([np.interp(idx[mask],np.arange(B.shape[1]),q)for q in B]);cc=np.sum(aa*bb)/np.sqrt(np.sum(aa*aa)*np.sum(bb*bb));scores.append((float(cc),float(lag)))
  windows.append({'user_window_seconds':[lo,hi],'shift_only_correlation_lag':max(scores)})
 out[name]['independent_window_alignment']=windows
 print(name,out[name],flush=True)
out['protocol']={'sample_rate':11025,'mono':'stereo arithmetic mean; captured already mono','stft_samples':2048,'hop_samples':551,'alignment':'max cosine of clipped frame-to-frame log-band-power changes; affine reference_time = speed * captured_time + offset','spectral_normalization':'each file band energy divided by sum of seven band energies across aligned overlap; no independent per-band gains','bands_hz':[55,110,220,440,880,1760,3520,5513],'limits':'band shares are not instrument-identification or missing-note proof; mono stereo cancellation possible'}
# Full vs dry source on identical native clock, without capture interpolation.
t,d=feat(load(P/'source_reference/dry60_v2.wav'));t,f=feat(load(P/'listening_comparison/01_SS_original_driver_reference.wav'));n=min(d.shape[1],f.shape[1]);d=d[:,:n];f=f[:,:n]
out['source_full_vs_dry']={'band_share_full_minus_dry_db':(10*np.log10((f.sum(1)/f.sum())/(d.sum(1)/d.sum()))).tolist()}
(P/'user_audio_v003/comparison.json').write_text(json.dumps(out,indent=2))
