"""Phase-insensitive fixed 100ms RMS envelope correlation, descriptive only."""
from pathlib import Path
import json,wave,hashlib,numpy as np
P=Path(__file__).resolve().parent;r=json.loads((P/'comparison-onset-v1/comparison.json').read_text())
paths=[P.parent/'reference/full/audio.wav',P.parent/'reference/return2-muted/audio.wav',P/'matrix-native.wav',P/'dry-native.wav'];names=['source_full','source_muted','matrix','dry'];anchors=[0,0,r['anchors_samples']['matrix'],r['anchors_samples']['dry']];expected=['b88f7723eee0f13bdf7600448650c63e67f428c777853e6f4cbf7302e06277c9','f159eceacdecee20769fbde73f6788f110ca5fd3206854b1bb492d9c31bf228c','39dbd47caf194f1ce22c92aaafcf087a7584c2aa281c9d45d9f3b31fa83bfe30','15ae1cea68864a6551b912fd4b67a7ea40394718318d6e81cd6cea85c97042c0'];e={}
for name,path,start,h in zip(names,paths,anchors,expected):
 if hashlib.sha256(path.read_bytes()).hexdigest()!=h:raise ValueError('input identity')
 with wave.open(str(path))as w:
  if w.getframerate()!=44100 or w.getnchannels()!=2 or w.getsampwidth()!=2 or start<0 or start+882000>w.getnframes():raise ValueError('PCM/anchor')
  w.setpos(start);x=np.frombuffer(w.readframes(882000),'<i2').reshape(200,4410,2).astype(float);e[name]=np.sqrt(np.mean(x*x,axis=(1,2)))
rows=[]
for lo,hi in ((0,2),(8,12),(0,20)):
 item={'window_seconds':[lo,hi]}
 for a,b in [('source_full','source_muted'),('matrix','dry'),('source_full','matrix'),('source_full','dry'),('source_muted','matrix'),('source_muted','dry')]:item[a+'_vs_'+b]=float(np.corrcoef(e[a][lo*10:hi*10],e[b][lo*10:hi*10])[0,1])
 rows.append(item)
report={'status':'DESCRIPTIVE_ENVELOPE_CORRELATIONS_NOT_ACCEPTANCE','results':rows,'method':'Pearson correlation of 100ms raw PCM RMS envelopes, fixed single onset anchors; correlation is scale-invariant but audio samples are not gain-normalized','limits':['Separate captures not phase-locked, source/target clocks and thresholds differ','Envelope shape correlation cannot identify DSP2 effect or prove perceived fidelity','SCSP source clipping and existing target approximations remain']};(P/'comparison-onset-v1/envelope-shape.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
