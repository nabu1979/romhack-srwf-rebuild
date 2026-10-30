"""Finite unchanged original-driver / DSP2 return-mute controlled pair.
Only original host image assembly and the existing bounded EFSDL-mute primitive.
Pinned approved harness/core; no source/core/original modifications.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,struct,wave,time,resource
import numpy as np
P=Path(__file__).resolve().parent; ROOT=P.parents[3]; REF=P.parent/'reference-audio'
sys.path.insert(0,str(REF));from build_family_plan import build
H=ROOT/'srwf-recovery/private/ss31-reference-recovery/toolchain/build/ssf_reference_harness'
I=ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files'
C=ROOT/'srwf-recovery/private/ss31-reference-recovery/toolchain/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc'
E={H:'0fa3e049b3ef8cacf34c6f82db4a12047a2bda648c763637a66ac2abfe7044ff',C:'18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243',I/'BGM.BIN':'97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131',I/'SDDRVS.TSK':'59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8',I/'0':'a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in E.items():assert sha(p)==h,(p,'identity')
base=P/'reference';assert not base.exists();base.mkdir()
subprocess.run([sys.executable,str(P/'build_reference.py'),'--record','10','--inputs',str(I),'--output',str(base)],check=True,stdout=subprocess.DEVNULL)
plan=build(base,probe=True);n=struct.unpack_from('<I',plan,8)[0];at=12;recs=[]
for _ in range(n):
 kind,addr,size=struct.unpack_from('<III',plan,at);end=at+12+size;recs.append((kind,addr,plan[at:end]));at=end
assert at==len(plan) and recs[-1][0]==2 and sum(x[0]==7 for x in recs)==614
mut=struct.pack('<III',6,0x100056,0)
plans={'full':plan,'return2-muted':b'SRHP'+struct.pack('<II',1,n+1)+b''.join(x[2]for x in recs[:-1])+mut+recs[-1][2]}
rows={};pcm={}
for name,p in plans.items():
 out=base/name;out.mkdir();(out/'plan.bin').write_bytes(p)
 with (out/'render.log').open('w')as log:
  t=time.monotonic();subprocess.run([str(H),str(base/'initial_batches.ssf'),str(out/'plan.bin'),str(out/'audio.wav'),str(out/'harness.json'),'20',str(out/'registers.csv')],check=True,stdout=log,stderr=subprocess.STDOUT,timeout=180)
 m=json.loads((out/'harness.json').read_text());before=dict(m['before_start_reads16']);assert m['preroll_frames']>=44100 and not before[0x8832]>>8 and m['mute_violation_observations']==0
 assert all(before[0x700+16*i]==0 for i in range(8))
 for kind,addr,raw in recs:
  if kind==7:assert before[addr]==(0 if name=='return2-muted' and addr==0x100056 else int.from_bytes(raw[12:],'big'))
 with wave.open(str(out/'audio.wav'),'rb')as w:
  assert(w.getnchannels(),w.getframerate(),w.getsampwidth(),w.getnframes())==(2,44100,2,20*44100)
  x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2).astype(np.int32);pcm[name]=x
 rows[name]=dict(seconds=20,wall_seconds=time.monotonic()-t,preroll_frames=m['preroll_frames'],peak=int(np.max(np.abs(x))),rms=float(np.sqrt(np.mean(x.astype(float)**2))),clipped_samples=int(np.count_nonzero((x==32767)|(x==-32768))),final_returns=[before[0x100016+32*i]for i in range(6)],positive_barriers=614,mute_violation_observations=0,files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f))for f in out.iterdir()if f.is_file()})
assert rows['full']['preroll_frames']==rows['return2-muted']['preroll_frames']
x=pcm['full'];y=pcm['return2-muted'];z=x-y
windows=[]
for a,b in [(0,2),(2,8),(8,12),(12,16),(16,20),(0,20)]:
 sl=slice(int(a*44100),int(b*44100));r=lambda v:float(np.sqrt(np.mean(v[sl].astype(float)**2)))
 windows.append(dict(start=a,end=b,full_rms=r(x),return2_muted_rms=r(y),difference_rms=r(z),difference_peak=int(np.max(np.abs(z[sl]))),sample_equal_fraction=float(np.mean(x[sl]==y[sl])),difference_lr_max=int(np.max(np.abs(z[sl,0]-z[sl,1])))))
result=dict(status='PASS_FINITE_ORIGINAL_DRIVER_DSP2_RETURN_PAIR_NOT_TARGET_ACCEPTANCE',inputs={str(p):h for p,h in E.items()},profile='Original bank0 mixer with five original command88 overrides; no commonSE0; not fullgame/hardware',records=rows,windows=windows,limits=['Return2 subtraction measures its contribution only when final mixing does not clip','No gain normalization/timewarp/per-event shift','Source timing/voice allocation, not target playback','All audio/derived score/register arrays private; canonical admission unchanged'])
(P/'reference-pair-results.json').write_text(json.dumps(result,indent=2)+'\n')
for p,h in E.items():assert sha(p)==h
print(json.dumps(dict(status=result['status'],rows=rows,windows=windows),indent=2))
