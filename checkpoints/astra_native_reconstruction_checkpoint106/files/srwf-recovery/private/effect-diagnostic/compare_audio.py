"""Private finite WAV comparison, a new protocol (not historical v5 metrics).
Shift-only search: no tempo warp, no independent per-band or per-channel fitting.
Numbers are timing/spectral diagnostics, not subjective fidelity or DSP proof.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from scipy.io import wavfile
from scipy.signal import stft,resample_poly
FS=44100;HOP=441;FEATURE_FS=22050

def read(path):
 rate,x=wavfile.read(path)
 if rate!=FS or x.dtype!=np.int16 or x.ndim!=2 or x.shape[1]!=2:raise ValueError('Stereo44100Hz16bitPCM required')
 if not 2*FS<=len(x)<=30*60*FS:raise ValueError('Finite2sec..30min capture required')
 return x.astype(np.float64)/32768

def features(x):
 x=resample_poly(x,1,2,axis=0)
 f,t,z=stft(x.T,FEATURE_FS,nperseg=2048,noverlap=2048-HOP,boundary='zeros',padded=True,axis=-1)
 power=np.sum(np.abs(z)**2,axis=0);keep=(f>=55)&(f<5000)
 pitch=np.rint(69+12*np.log2(f[keep]/440)).astype(int)%12
 chroma=np.array([np.sum(power[keep][pitch==k],axis=0)for k in range(12)])
 chroma/=np.maximum(np.sqrt(np.sum(chroma**2,axis=0)),1e-20)
 env=np.log(np.sum(power[keep],axis=0)+1e-14)
 return t,env,chroma

def compare(reference,capture):
 tr,er,cr=features(reference);tc,ec,cc=features(capture)
 # Ignore STFT boundary frames to avoid framing zero-pad alignment bias.
 trim=3;er=er[trim:-trim];cr=cr[:,trim:-trim];n=len(er)
 if len(ec)<len(er)+2*trim:raise ValueError('Capture shorter than reference')
 active=np.sum(cr**2,axis=0)>.5
 centered=er-er.mean();nr=np.linalg.norm(centered)
 if nr<1e-8 or not np.any(active):raise ValueError('Reference lacks varying envelope')
 scores=[]
 for offset in range(len(ec)-n-2*trim+1):
  e=ec[offset+trim:offset+trim+n];c=cc[:,offset+trim:offset+trim+n];ce=e-e.mean();den=nr*np.linalg.norm(ce)
  envelope=float(centered@ce/den)if den>1e-15 else -1.
  chroma=float(np.mean(np.sum(cr[:,active]*c[:,active],axis=0)))
  scores.append((.5*envelope+.5*chroma,envelope,chroma,offset))
 best=max(scores);offset=best[3];seconds=offset*HOP/FEATURE_FS;frame=round(seconds*FS)
 nraw=min(len(reference),len(capture)-frame);a=reference[:nraw];b=capture[frame:frame+nraw]
 return {'capture_start_seconds':seconds,'aligned_seconds':nraw/FS,'shift_only_log_envelope_correlation':best[1],'shift_only_chroma_cosine':best[2],'alignment_objective':best[0],'reference_rms':float(np.sqrt(np.mean(a*a))),'capture_rms':float(np.sqrt(np.mean(b*b))),'reference_peak':float(np.max(np.abs(a))),'capture_peak':float(np.max(np.abs(b))),'capture_clipped_samples':int(np.count_nonzero(np.abs(b)>=32767/32768)),'reference_frames':len(reference),'capture_frames':len(capture)}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 if not __debug__:raise RuntimeError('Assertions required')
 r=compare(read(a.reference),read(a.capture));r.update(protocol={'name':'shift_only_stereo_power_envelope_chroma_v1','feature_rate_hz':FEATURE_FS,'stft_samples':2048,'hop_samples':HOP,'chroma':'Nearest MIDI pitch class; stereo power summed, no stereo mean cancellation; silent reference frames excluded from chroma mean','alignment':'Single global20ms offset over full reference; equal log-envelope correlation and chroma cosine; no time-warp','limits':['New measurement protocol; do not compare numbers directly to historical v4/v5 correlations','Different phase, allocator history, global effect state, capture mixing and timing can confound scores','No title identity, missing-note, DSP-equivalence or subjective acceptance conclusion']},inputs={str(p):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in(a.reference,a.capture)})
 with a.out.open('x')as f:json.dump(r,f,indent=2);f.write('\n')
 print(json.dumps(r,indent=2))
if __name__=='__main__':main()
