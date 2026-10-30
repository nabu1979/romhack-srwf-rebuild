"""Phase-insensitive raw PCM band energy, using predeclared captured anchors."""
from pathlib import Path
import json,hashlib,wave,numpy as np
P=Path(__file__).resolve().parent
REPORT=P/'comparison-onset-v1/comparison.json';r=json.loads(REPORT.read_text());need=lambda x,m:None if x else (_ for _ in()).throw(ValueError(m))
paths=[P.parent/'reference/full/audio.wav',P.parent/'reference/return2-muted/audio.wav',P/'matrix-native.wav',P/'dry-native.wav'];names=['source_full','source_muted','matrix','dry'];anchors=[0,0,r['anchors_samples']['matrix'],r['anchors_samples']['dry']];a={}
expected=['b88f7723eee0f13bdf7600448650c63e67f428c777853e6f4cbf7302e06277c9','f159eceacdecee20769fbde73f6788f110ca5fd3206854b1bb492d9c31bf228c','39dbd47caf194f1ce22c92aaafcf087a7584c2aa281c9d45d9f3b31fa83bfe30','15ae1cea68864a6551b912fd4b67a7ea40394718318d6e81cd6cea85c97042c0']
for name,path,start,want in zip(names,paths,anchors,expected):
 digest=hashlib.sha256(path.read_bytes()).hexdigest();need(digest==want,'input changed after comparison')
 with wave.open(str(path)) as w:
  need(w.getnchannels()==2 and w.getsampwidth()==2 and w.getframerate()==44100 and start>=0 and start+882000<=w.getnframes(),'PCM/anchor bounds');w.setpos(start);a[name]=np.frombuffer(w.readframes(882000),'<i2').reshape(-1,2).astype(float)
bands=[(0,125),(125,500),(500,2000),(2000,8000),(8000,22051)];result=[]
for lo,hi in ((0,2),(8,12)):
 row={'window_seconds':[lo,hi],'bands_hz':[list(b)for b in bands],'band_rms':{}}
 for name in names:
  x=a[name][lo*44100:hi*44100];n=len(x);s=np.fft.rfft(x,axis=0);f=np.fft.rfftfreq(n,1/44100);w=np.full(len(f),2.);w[0]=1.;w[-1]=1.;powers=np.sum(abs(s)**2,axis=1)*w/(n*n*2)
  row['band_rms'][name]=[float(np.sqrt(powers[(f>=l)&(f<h)].sum()))for l,h in bands]
 result.append(row)
report={'status':'FIXED_WINDOW_BAND_ENERGY_NOT_ISOLATED_STEM_OR_QUALITY_PASS','bands':result,'source_comparison':str(REPORT),'method':'Parseval RMS in fixed frequency bands on raw PCM, no waveform gain adjustment or shift optimization','limits':['Independent target runs can differ in oscillator phase, interference and timing','Mixed full/dry changes are not isolated effect stems','Source pre-WAV SCSP clipping can affect subtraction','No perception, exact SCSP equivalence or quality acceptance claim']}
(P/'comparison-onset-v1/band-energy.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
