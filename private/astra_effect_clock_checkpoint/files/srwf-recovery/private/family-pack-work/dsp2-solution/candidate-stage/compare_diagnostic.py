"""Private fixed-window PCM comparison; explicit recorded anchors, no waveform fitting."""
from pathlib import Path
import argparse,hashlib,json,wave,numpy as np
P=Path(__file__).resolve().parent
WINDOWS=((0,2),(8,12),(0,20))
def need(x,msg):
 if not x:raise ValueError(msg)
def read(path,start=0):
 with wave.open(str(path),'rb')as w:
  need(w.getnchannels()==2 and w.getsampwidth()==2 and w.getframerate()==44100 and w.getcomptype()=='NONE','16-bit stereo 44100Hz PCM required')
  need(type(start) is int and start>=0 and start+20*44100<=w.getnframes(),'capture shorter than fixed window')
  w.setpos(start);data=np.frombuffer(w.readframes(20*44100),dtype='<i2').reshape(-1,2).astype(np.int64)
 return data
def summarize(x):
 x=x.astype(np.float64);return {'rms_total':float(np.sqrt(np.mean(x*x))),'rms_channels':[float(v)for v in np.sqrt(np.mean(x*x,axis=0))],'peak':int(np.max(np.abs(x)))}
def compare(a,b,oa,ob):
 rows=[]
 for lo,hi in WINDOWS:
  i,j=lo*44100,hi*44100;need(oa+i>=0 and ob+i>=0 and oa+j<=len(a) and ob+j<=len(b),'capture shorter than requested fixed windows')
  x=a[oa+i:oa+j];y=b[ob+i:ob+j];rows.append({'window_seconds':[lo,hi],'first':summarize(x),'second':summarize(y),'first_minus_second':summarize(x-y),'first_wav_rail_samples':int(np.count_nonzero((x==32767)|(x==-32768))),'second_wav_rail_samples':int(np.count_nonzero((y==32767)|(y==-32768)))})
 return rows
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--matrix',type=Path,required=True);ap.add_argument('--dry',type=Path,required=True);ap.add_argument('--matrix-anchor-samples',type=int,required=True);ap.add_argument('--dry-anchor-samples',type=int,required=True);ap.add_argument('--anchor-evidence',required=True,help='Recorded play/capture timeline, NOT a fitted waveform shift');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve();need(P in out.parents and not out.exists(),'fresh private output');need(a.anchor_evidence.strip(),'anchor evidence required')
 full=P.parent/'reference/full/audio.wav';muted=P.parent/'reference/return2-muted/audio.wav'
 need(sha(full)=='b88f7723eee0f13bdf7600448650c63e67f428c777853e6f4cbf7302e06277c9' and sha(muted)=='f159eceacdecee20769fbde73f6788f110ca5fd3206854b1bb492d9c31bf228c','source reference hash mismatch')
 fs=read(full);ms=read(muted);mt=read(a.matrix,a.matrix_anchor_samples);dt=read(a.dry,a.dry_anchor_samples)
 report={'status':'FIXED_WINDOW_PAIR_METRICS_NOT_QUALITY_APPROVAL','inputs':{str(x):sha(x)for x in (full,muted,a.matrix,a.dry)},'anchors_samples':{'source_full':0,'source_muted':0,'matrix':a.matrix_anchor_samples,'dry':a.dry_anchor_samples},'anchor_evidence':a.anchor_evidence,'windows_source_full_vs_return2_muted':compare(fs,ms,0,0),'windows_target_matrix_vs_dry':compare(mt,dt,0,0),'method':'raw PCM subtraction within each same-platform pair; fixed user-provided capture-start anchors; no gain normalization, fitted shift or timewarp','limits':['Source WAV output is 27/32 scaled; no WAV rail does not exclude earlier SCSP clipping','Source full-minus-muted is not an exact wet stem where mixed output clips','Independent target captures are not guaranteed phase-locked; subtraction can include oscillator/timing/SE differences, not only DSP2 contribution','Target/source residual, interpolation, envelopes and latency remain separate','Numerical differences are not subjective or whole-game acceptance']}
 out.mkdir();(out/'comparison.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
