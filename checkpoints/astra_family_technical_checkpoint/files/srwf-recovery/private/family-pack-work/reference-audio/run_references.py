"""Finite private original SS driver renders; reuses exact approved built harness.
No emulator recompilation, install, GUI, media edit or external upload.
"""
from pathlib import Path
import hashlib,json,subprocess,resource,time,wave,struct,datetime
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
H=ROOT/'srwf-recovery/private/ss31-reference-recovery/toolchain/build/ssf_reference_harness'
INPUT=ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files'
CORE=ROOT/'srwf-recovery/private/ss31-reference-recovery/toolchain/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc'
EXPECTED={H:'0fa3e049b3ef8cacf34c6f82db4a12047a2bda648c763637a66ac2abfe7044ff',CORE:'18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243',INPUT/'BGM.BIN':'97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131',INPUT/'SDDRVS.TSK':'59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8',INPUT/'0':'a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409',ROOT/'srwf-recovery/repo/tools/ssf_reference_harness.cpp':'7a08c97297641497c0cb311b1b96580b62525ad43b2244da757a16db924efe93'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for path,expected in EXPECTED.items():assert sha(path)==expected,(path,'identity')
rows=[]
def save():
 (P/'references-status.json').write_text(json.dumps(dict(status='RUNNING'if len(rows)<5 else'FIVE_FINITE_REFERENCES_VERIFIED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d',prerequisites={str(p):h for p,h in EXPECTED.items()},profile='Original bank0 mixer; no commonSE0; originalfive88overrides; not fullgame/hardware capture',records=rows),indent=2)+'\n')
def cap():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
for record,seconds in [(7,15),(8,15),(9,15),(14,40),(61,56)]:
 out=P/f'record-{record}';out.mkdir(exist_ok=False);save()
 subprocess.run(['python',str(P/'build_family_reference.py'),'--record',str(record),'--inputs',str(INPUT),'--output',str(out)],check=True,stdout=subprocess.DEVNULL)
 subprocess.run(['python',str(P/'build_family_plan.py'),str(out),str(out/'positive-plan.bin'),'--probe'],check=True)
 cmd=[str(H),str(out/'initial_batches.ssf'),str(out/'positive-plan.bin'),str(out/f'ss-record{record}.wav'),str(out/'harness.json'),str(seconds),str(out/'registers.csv')]
 start=time.monotonic()
 with (out/'render.log').open('w')as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,preexec_fn=cap,timeout=180)
 elapsed=time.monotonic()-start
 contract=json.loads((out/'contract.json').read_text());run=json.loads((out/'harness.json').read_text());ram=(out/'initial_image.bin').read_bytes();plan=(out/'positive-plan.bin').read_bytes();before=dict(run['before_start_reads16'])
 assert run['preroll_frames']>=44100 and before[0x8832]>>8==0
 assert all(before[0x700+16*i]==0 for i in range(8))
 assert all(before[a]>>8==0x80 for a in (0x504,0x524,0x534,0x53c))
 assert plan[:8]==b'SRHP\x01\0\0\0';n=struct.unpack_from('<I',plan,8)[0];at=12;barriers=0
 for _ in range(n):
  kind,addr,size=struct.unpack_from('<III',plan,at);at+=12;data=plan[at:at+size];at+=size
  assert kind not in(1,6)
  if kind==7:assert before[addr]==int.from_bytes(data,'big');barriers+=1
 assert at==len(plan)and barriers==614
 wav=out/f'ss-record{record}.wav'
 with wave.open(str(wav),'rb')as w:
  assert(w.getnchannels(),w.getframerate(),w.getsampwidth(),w.getnframes())==(2,44100,2,seconds*44100)
  pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)
 nz=np.flatnonzero(np.any(pcm!=0,axis=1));assert len(nz)>0 and run['nonzero_samples']>0
 metadata=dict(record=record,status='PASS_FINITE_ISOLATED_SOURCE_REFERENCE',seconds=seconds,render_wall_seconds=elapsed,positive_barriers=barriers,first_nonzero_frame=int(nz[0]),last_nonzero_frame=int(nz[-1]),peak=int(np.max(np.abs(pcm.astype(np.int32)))),rms=float(np.sqrt(np.mean(pcm.astype(float)**2))),clipped_samples=int(np.count_nonzero((pcm==32767)|(pcm==-32768))),final_return_words=[before[0x100016+i*32]for i in range(6)],wav_sha256=sha(wav),outputs={p.name:dict(bytes=p.stat().st_size,sha256=sha(p))for p in out.iterdir()if p.is_file()},limits=['Originaldriver isolated reconstructedhoststate, not fullgame/hardwarecapture','Originalbank0mixernocommonSE0;sourceDSPandnativePSreverbdiffer','Allmusicassets/registerCSVstayprivate'])
 (out/'verification.json').write_text(json.dumps(metadata,indent=2)+'\n');rows.append(metadata);save();print(json.dumps({k:v for k,v in metadata.items()if k not in('outputs','limits')}),flush=True)
for path,expected in EXPECTED.items():assert sha(path)==expected
