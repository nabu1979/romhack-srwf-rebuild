"""Fixed-global-shift, unscaled stereo feature-window diagnostics.
No waveform timewarp, per-event alignment fit, gain fit, or normalization.
Cosines are labeled analytical ratios only; raw window and band RMS are retained.
Polyphonic mixed windows do not isolate a particular voice or establish fidelity.
"""
from pathlib import Path
import argparse,json,hashlib,sys,math
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/effect-diagnostic'))
from compare_audio import read,compare
FS=44100
BANDS=[(0,200),(200,1000),(1000,3000),(3000,8000),(8000,16000),(16000,22051)]
def info(path):return dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def spectrum(audio):
 n=len(audio);win=np.hanning(n);z=np.fft.rfft(audio*win[:,None],axis=0);p=np.sum(np.abs(z)**2,axis=1)
 scale=2/(n*np.sum(win*win)*2);p*=scale;p[0]*=.5
 if n%2==0:p[-1]*=.5
 f=np.fft.rfftfreq(n,1/FS)
 bands=[float(np.sqrt(np.sum(p[(f>=lo)&(f<hi)])))for lo,hi in BANDS]
 return p,bands
def metrics(a,b):
 pa,ba=spectrum(a);pb,bb=spectrum(b);den=np.linalg.norm(pa)*np.linalg.norm(pb)
 return dict(reference_rms=float(np.sqrt(np.mean(a*a))),capture_rms=float(np.sqrt(np.mean(b*b))),reference_peak=float(np.max(np.abs(a))),capture_peak=float(np.max(np.abs(b))),power_spectrum_cosine=float(pa@pb/den)if den else None,band_rms=[dict(hz=[lo,hi],reference=xa,capture=xb,capture_over_reference_db=20*math.log10(xb/xa)if xa>0 and xb>0 else None)for(lo,hi),xa,xb in zip(BANDS,ba,bb)])
def run(record):
 root=P/f'record-{record}';capture=P.parent/'build-01'/f'duckstation-family-record{record}.wav';meta=capture.with_suffix('.metadata.json')
 if not meta.exists():meta=root/'capture-finalization.json'
 if not meta.exists():return dict(record=record,status='AWAITING_FINALIZED_CAPTURE_METADATA')
 cm=json.loads(meta.read_text());assert info(capture)['sha256']==cm['sha256'],'Finalized capture hash differs'
 reference=root/f'ss-record{record}.wav';a=read(reference);b=read(capture)
 comparison_file=root/'shift-only-comparison.json'
 if comparison_file.exists():comparison=json.loads(comparison_file.read_text())
 else:
  comparison=compare(a,b);comparison.update(protocol='same effect-diagnostic shift_only_stereo_power_envelope_chroma_v1; globaloffsetonly; noaudio gainnormalization',inputs={str(reference):info(reference),str(capture):info(capture)})
  comparison_file.write_text(json.dumps(comparison,indent=2)+'\n')
 shift=comparison['capture_start_seconds'];notes=json.loads((root/'feature-coverage.json').read_text())['observed_source_windows']
 if record in(7,8,14):selected=notes
 elif record==9:selected=notes[:8]
 else:selected=[n for n in notes if n['onset_seconds']<15]
 windows=[]
 for n in selected:
  onset=n['onset_seconds'];gate=n['gate_end_seconds']
  if record==7:lo=max(0,onset-.05);hi=onset+.12
  elif record==8:lo=max(0,onset-.03);hi=(gate or onset+.25)+.42
  elif record==9:lo=onset-.03;hi=onset+(.24 if n['attributes']['sa']==0xb000+952 else .38)
  elif record==14:lo=onset+.08;hi=min(gate or onset+2,onset+2.0)
  else:lo=onset+.15;hi=min(gate or onset+3,onset+3.7)
  hi=min(hi,len(a)/FS);fa,fb=round(lo*FS),round((lo+shift)*FS);length=round((hi-lo)*FS)
  assert min(fa,fb)>=0 and fa+length<=len(a)and fb+length<=len(b)
  windows.append(dict(slot=n['slot'],source_onset_s=onset,source_gate_end_s=gate,source_attributes=n['attributes'],reference_interval_s=[lo,hi],capture_interval_s=[lo+shift,hi+shift],sample_frames=length,diagnostics=metrics(a[fa:fa+length],b[fb:fb+length])))
 result=dict(record=record,status='FEATURE_WINDOWS_INCLUDED_AND_DIAGNOSED_NOT_VOICE_ISOLATION_OR_ACCEPTANCE',global_shift_seconds=shift,wholephrase=comparison,feature_windows=windows,coverage_count=len(windows),inputs={str(reference):info(reference),str(capture):info(capture)},limits=['Oneglobalshiftfromwholephrase; noindependentperwindowrealignment or normalization','RawstereoPCM compared; originalisolatedsourcevsactualPSgamehave different mixers/DSP/voicehistory','Mixedfrequencywindowdoesnotprovewhichvoiceproduced energy or eliminatebackgroundmasking','Correlationsandcosinesarenot missingnoteorqualityacceptancetests'])
 (root/'feature-window-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
 return dict(record=record,status=result['status'],shift=shift,envelope=comparison['shift_only_log_envelope_correlation'],chroma=comparison['shift_only_chroma_cosine'],feature_windows=len(windows),spectral_cosines=[round(w['diagnostics']['power_spectrum_cosine'],4)for w in windows])
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--records',type=int,nargs='*',default=[7,8,9,14,61]);args=ap.parse_args();rows=[run(r)for r in args.records];(P/'comparison-status.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
