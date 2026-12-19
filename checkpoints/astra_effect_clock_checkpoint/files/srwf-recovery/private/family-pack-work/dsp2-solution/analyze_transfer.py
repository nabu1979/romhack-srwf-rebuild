"""Closed-form record10 bus2 model vs existing pinned-core finite DSP trace.
Derived from original steps26..53, requiring fixed MPRO/COEF and output2 route.
Exact integer arithmetic is distinct from simplified real-valued gain/clipping.
"""
from pathlib import Path
import numpy as np,json,wave,hashlib
P=Path(__file__).resolve().parent
x=np.loadtxt(P/'source-dsp-trace.csv',delimiter=',',skiprows=1,usecols=(0,3,19,33,34),dtype=np.int64)
sample,mix,actual,left,right=x.T
sat=lambda x:np.clip(x,-0x800000,0x7fffff)
def model(mix):
 q=sat((mix*16*4095)>>12)
 clips=np.zeros_like(q,dtype=bool)
 for _ in range(11):
  v=((q*3727)>>12)*2;clips|=(v<-0x800000)|(v>0x7fffff);q=sat(v)
 q=sat((q*1966)>>12);q=sat((q*4095)>>12)
 return q>>8,clips
pred,clips=model(mix)
m=json.loads((P/'reference/full/harness.json').read_text());start=m['preroll_frames'];valid=sample>=start
with wave.open(str(P/'reference/full/audio.wav'),'rb')as w:y=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2).astype(np.int64)
r=((np.column_stack((left,right))*27+16)>>5)[start:start+len(y)]
rawdiff=r-y
# Only one registered global alignment, zero shift here. No fitting.
rows=[]
for a,b in [(0,2),(2,8),(8,12),(12,16),(16,20),(0,20)]:
 v=(sample>=start+a*44100)&(sample<start+b*44100);nonzero=v&(mix!=0)
 rows.append(dict(start=a,end=b,mix2_abs_peak=int(np.max(abs(mix[v]))),efreg2_peak=int(np.max(abs(actual[v]))),efreg2_rms=float(np.sqrt(np.mean(actual[v].astype(float)**2))),bus_nonzero_samples=int(nonzero.sum()),saturated_samples=int(np.count_nonzero(clips&v)),saturated_nonzero_fraction=float(np.mean(clips[nonzero]))if nonzero.any()else 0,model_max_error=int(np.max(abs(pred[v]-actual[v]))),native_clipped_channels=int(np.count_nonzero((np.abs(x[v,3:5])==32767)|(x[v,3:5]==-32768)))))
gain=(4095/4096)**2*(2*3727/4096)**11*(1966/4096)/16
lut,lc=model(np.arange(-524288,524288,dtype=np.int64));edges=np.flatnonzero(lc);linear_n=np.flatnonzero(~lc)-524288
result=dict(status='EXACT_REDUCED_MODEL_PASS'if np.array_equal(pred,actual)else'REDUCED_MODEL_MISMATCH',trace_rows=len(x),compared_samples=int(valid.sum()),model_max_abs_error=int(np.max(abs(pred-actual))),model_error_samples=int(np.count_nonzero(pred!=actual)),source_replay_zero_shift_pcm=dict(equal_samples=int(np.count_nonzero(rawdiff==0)),total_samples=rawdiff.size,max_abs_error=int(np.max(abs(rawdiff))),rms_error=float(np.sqrt(np.mean(rawdiff.astype(float)**2)))),transfer=dict(real_valued_small_signal_gain_per_mix2= gain,unsaturated_mixs_integer_interval=[int(linear_n.min()),int(linear_n.max())],plateau_min=int(lut.min()),plateau_max=int(lut.max()),algorithm='x=sat24((signed20(MIXS2)<<4)*4095>>12); repeat11 x=sat24(2*((x*3727)>>12)); x=sat24(x*1966>>12); x=sat24(x*4095>>12); EF2=x>>8',memory='No intersample state beyond upstream one-sample MIXS latency; shared nonlinear sum; floor quantization asymmetry retained'),windows=rows,limits=['Finite driver reference differs from fullgame state/SE-bank mixer','Gain is not amplitude normalization and not a target mapping','Output WAV gain27/32 means clipping must be read before conversion, not tested only at32767 WAV','Source register replay equality is reported and not assumed'])
(P/'transfer-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
