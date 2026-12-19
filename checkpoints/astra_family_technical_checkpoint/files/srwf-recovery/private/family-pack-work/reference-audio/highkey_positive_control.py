"""Bounded positive/negative controls for a waveform diagnostic, not acceptance.
All frequency filtering and cosine normalization are analysis only; no WAV writes.
"""
from pathlib import Path
import importlib.util,json,sys,numpy as np
from scipy.signal import butter,sosfiltfilt,correlate
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/astra-common-converter/high_pitch'))
from high_pitch import make_record7_candidate
sys.path.insert(0,str(ROOT/'srwf-recovery/private/effect-diagnostic'))
from compare_audio import read
# Import existing private predictor, which verifies staged sample and pinned core.
spec=importlib.util.spec_from_file_location('matched',P/'match_highkey.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
inputs=ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files'
adpcm,meta,source=make_record7_candidate((inputs/'BGM.BIN').read_bytes(),(inputs/'SDDRVS.TSK').read_bytes());assert adpcm==m.adpcm
source=np.array(source,dtype=float)
ref=read(P/'record-7/ss-record7.wav');cap=m.audio
skip=40;length=1200
rows=[]
for cutoff in (0,2000,4000,8000):
 def filt(x):
  if not cutoff:return x
  return sosfiltfilt(butter(4,cutoff,fs=44100,btype='highpass',output='sos'),x,axis=0)
 templates={'exact_source':filt(source)[skip:skip+length],'staged_spu':filt(m.y)[skip:skip+length]}
 for kind,a in [('source',ref),('capture',cap)]:
  x=filt(a);template=templates['exact_source'if kind=='source'else'staged_spu'];template=template-template.mean();tn=np.linalg.norm(template)
  def scan(start,end):
   lo=round(start*44100)+skip;hi=round(end*44100)+skip;out=[]
   for channel in range(2):
    z=x[lo:hi+length,channel];dots=correlate(z,template,mode='valid',method='fft');cs=np.r_[0,np.cumsum(z)];c2=np.r_[0,np.cumsum(z*z)];var=np.maximum(c2[length:]-c2[:-length]-(cs[length:]-cs[:-length])**2/length,1e-24);score=dots/(tn*np.sqrt(var));i=int(np.argmax(score));out.append(dict(channel=channel,cosine=float(score[i]),waveform_start_s=(lo+i-skip)/44100))
   return out
  for i,n in enumerate(m.notes):
   onset=n['onset_seconds']+(m.shift if kind=='capture'else 0)
   rows.append(dict(kind=kind,highpass_hz=cutoff,note=i+1,expected_onset_s=onset,positive_window=scan(onset-.08,onset+.08),preonset_control=scan(onset-.4,onset-.15)))
r=dict(status='POSITIVE_CONTROL_DIAGNOSTIC_NOT_AUDIO_ACCEPTANCE',rendered_frames=len(source),exact_source_pcm_sha256=meta['pre_adpcm_pcm_sha256'],signature_frames=length,rows=rows,limits=['No WAV modified or written; analyses do not change fixed global comparison shift','Mixed voices, output resampling, decoder/envelope/mix omissions can make a negative match inconclusive','Per-event search is diagnostic only; local lags never used for alignment/timewarp'])
(P/'record-7/highkey-positive-controls.json').write_text(json.dumps(r,indent=2)+'\n')
for cutoff in(0,2000,4000,8000):
 for kind in('source','capture'):
  rs=[r for r in rows if r['kind']==kind and r['highpass_hz']==cutoff]
  print(cutoff,kind,[(round(max(c['cosine']for c in r['positive_window']),3),round(max(c['cosine']for c in r['preonset_control']),3))for r in rs])
