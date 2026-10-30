"""Diagnostic search for the exact staged high-key waveform in unscaled capture.
No audio output, gain fit, alignment modification, or acceptance result.
The predicted ADPCM/Gaussian signature omits envelope/mix/background voices.
"""
from pathlib import Path
import json,re,hashlib,sys
import numpy as np
from scipy.signal import correlate
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/effect-diagnostic'))
from compare_audio import read
cache=ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-7'
sm=json.loads((cache/'instruments.json').read_text())['samples'][21]
bank=(cache/'samples.adpcm').read_bytes();adpcm=bank[sm['bank_offset']:sm['bank_offset']+sm['adpcm_size']]
assert hashlib.sha256(adpcm).hexdigest()==sm['sha256']
source=P.parent/'rr0/private-official-source/spu.cpp';raw=source.read_text();assert hashlib.sha256(source.read_bytes()).hexdigest()=='275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d'
table=raw.split('static constexpr std::array<s16, 0x200> gauss = {{',1)[1].split('}};',1)[0]
gauss=[int(x,16)for x in re.findall(r'-?0x[0-9A-Fa-f]+',table)];assert len(gauss)==512
weights=[gauss[i]for i in(255,511,256,0)]
# Pinned decoder sums separately truncated predictor products (not old codec's
# rounded sum). Original staged bytes stay unchanged.
coeffs=[(0,0),(60,0),(115,-52),(98,-55),(122,-60)];samples=[];old=older=0
for i in range(0,len(adpcm),16):
 block=adpcm[i:i+16];shift=block[0]&15;f=block[0]>>4;assert shift<=12 and f<5
 a,b=coeffs[f]
 for byte in block[2:]:
  for nibble in(byte&15,byte>>4):
   signed=nibble if nibble<8 else nibble-16
   value=max(-32768,min(32767,(signed<<(12-shift))+((old*a)>>6)+((older*b)>>6)))
   samples.append(value);older,old=old,value
# At fixedpitch4096, Gaussian fractionalphase remains0. KeyOn sampleindex3
# uses the first four decoded samples; startup/ADSR not included in template.
samples=np.array(samples,dtype=np.int64)
y=np.array([sum((int(samples[j+k])*weights[k])>>14 for k in range(4))>>1 for j in range(len(samples)-3)],dtype=float)
skip=40;length=1200;template=y[skip:skip+length];template-=template.mean();template_norm=np.linalg.norm(template)
capture=P.parent/'build-01/duckstation-family-record7.wav';audio=read(capture)
shift=json.loads((P/'record-7/shift-only-comparison.json').read_text())['capture_start_seconds']
notes=json.loads((P/'record-7/feature-coverage.json').read_text())['observed_source_windows']
def scan(lo,hi):
 lo=max(0,lo);hi=min(len(audio)-length,hi);out=[]
 for ch in range(2):
  x=audio[lo:hi+length,ch];dot=correlate(x,template,mode='valid',method='fft');cs=np.r_[0,np.cumsum(x)];c2=np.r_[0,np.cumsum(x*x)]
  sums=cs[length:]-cs[:-length];variance=np.maximum(c2[length:]-c2[:-length]-sums*sums/length,1e-24)
  cos=dot/(template_norm*np.sqrt(variance));ix=int(np.argmax(cos));out.append(dict(channel=ch,cosine=float(cos[ix]),template_middle_start_s=(lo+ix)/44100,predicted_waveform_start_s=(lo+ix-skip)/44100))
 return out
rows=[]
for n in notes:
 predicted=n['onset_seconds']+shift
 best=scan(round((predicted-.08)*44100)+skip,round((predicted+.08)*44100)+skip)
 rows.append(dict(source_observed_onset_s=n['onset_seconds'],global_shift_expected_onset_s=predicted,search_halfwindow_s=.08,channel_matches=best,limits='Bounded local lag is a measurement only; primary comparison keeps original global shift'))
# Negative-control windows precede each observed onset by0.15..0.4s; same
# signature/length/search protocol, no threshold chosen from resulting scores.
controls=[]
for n in notes:
 predicted=n['onset_seconds']+shift
 controls.append(dict(control_interval_s=[predicted-.4,predicted-.15],channel_matches=scan(round((predicted-.4)*44100),round((predicted-.15)*44100))))
r=dict(status='DIAGNOSTIC_MATCHED_SIGNATURE_NOT_AUDIO_FIDELITY_ACCEPTANCE',sample_sha256=sm['sha256'],decoder_gaussian_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),signature_frames=length,signature_start_after_decoded_frame=skip,gaussian_phase0_coefficients=weights,global_shift_seconds=shift,matches=rows,preonset_negative_controls=controls,limits=['No PCM produced or manipulated; observed capture is unscaled','Cosine is a match diagnostic, not waveform normalization or fitted gain','Envelope, nativevolume,pan,SPUDSPandothervoicesomittedfromsignature;matchdoesnotprovecompletequality','Per-eventlagisreportednotusedtoretimecomparison; no timewarp'])
(P/'record-7/highkey-signature-matches.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
