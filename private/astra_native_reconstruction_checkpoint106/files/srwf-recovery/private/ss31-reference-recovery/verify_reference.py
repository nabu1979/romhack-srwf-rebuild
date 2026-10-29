"""Read-only positive checks for recovered isolated SS31 reference, private only."""
from pathlib import Path
import hashlib,json,struct,wave,datetime,subprocess
import numpy as np

root=Path(__file__).resolve().parent
r=root/'srwf-work/private/source_reference'
contract=json.loads((r/'contract.json').read_text())
run=json.loads((r/'ss31_original_driver_full60.json').read_text())
ram=(r/'mio31_initial_ram.bin').read_bytes()
plan=(r/'positive_full.bin').read_bytes()
assert plan[:8]==b'SRHP\x01\0\0\0'
count=struct.unpack_from('<I',plan,8)[0];at=12;records=[]
for _ in range(count):
 kind,addr,n=struct.unpack_from('<III',plan,at);at+=12
 records.append((kind,addr,plan[at:at+n]));at+=n
assert at==len(plan)
assert not any(kind in (1,6) for kind,_,_ in records), 'no RAM patches or effect mute in full reference'
assert sum(kind==7 for kind,_,_ in records)==614
assert sum(kind==5 and addr==0x8832 for kind,addr,_ in records)==1
assert sum(kind==2 for kind,_,_ in records)==1
assert contract['archive_record']==31 and not contract['common_se0_loaded']
assert contract['final_valid_mixer_bank']==0
assert run['preroll_frames']>=44100
before=dict(run['before_start_reads16'])
for addr in (0x504,0x524,0x534,0x53c): assert before[addr]>>8==0x80
assert before[0x8832]>>8==0
assert all(before[0x700+16*i]==0 for i in range(8))
for kind,addr,payload in records:
 if kind==7: assert before[addr]==int.from_bytes(payload,'big'),hex(addr)
dsp=next(c for c in contract['copies'] if c['name']=='dsp_program0')
fx=ram[dsp['address']:dsp['address']+dsp['bytes']]
for off,base,n in ((0x40,0x100700,64),(0xc0,0x100780,32),(0x140,0x100800,512)):
 assert all(before[base+2*i]==int.from_bytes(fx[off+2*i:off+2*i+2],'big') for i in range(n))
assert [before[0x100016+32*i] for i in range(6)]==[0xe0]*5+[0xef]
expected=[dict(channel=8,key=34,pitch=0x6b20,tl=0x2a,direct=0xea),dict(channel=15,key=36,pitch=0x7000,tl=0x26,direct=0xff)]
for e in expected:e.update(sa=0x2973a,lsa=0,lea=0x697f,eg1=0x1f,eg2=0x1f,lfo=0,dsp_input=0xe)
valid=[];observed=[]
for snap in run['snapshots']:
 if snap['frame']>8820: break
 d=dict(snap['reads16']);found=[]
 for e in expected:
  slots=[i for i in range(32) if d.get(0x803a+i*64,0)&8 and d.get(0x8002+i*64)==e['channel']<<8|e['key']]
  if len(slots)!=1:continue
  i=slots[0];b=0x100000+i*32
  actual=dict(sa=((d[b]&15)<<16)|d[b+2],lsa=d[b+4],lea=d[b+6],eg1=d[b+8],eg2=d[b+10],tl=d[b+12]&255,pitch=d[b+16],lfo=d[b+18],dsp_input=d[b+20],direct=d[b+22]>>8)
  diffs={k:[e[k],v] for k,v in actual.items() if e[k]!=v}
  observed.append(dict(frame=snap['frame'],slot=i,channel=e['channel'],key=e['key'],mismatches=diffs))
  if not diffs:found.append(dict(frame=snap['frame'],slot=i,channel=e['channel'],key=e['key'],actual=actual))
 if len(found)==2:valid=found;break
assert len(valid)==2,observed
wav=r/'ss31_original_driver_full60.wav'
with wave.open(str(wav),'rb') as w:
 assert (w.getnchannels(),w.getframerate(),w.getsampwidth(),w.getnframes())==(2,44100,2,2646000)
 pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)
nonzero=np.flatnonzero(np.any(pcm!=0,axis=1))
assert len(nonzero)>0 and run['nonzero_samples']>0
ef_nonzero=[s['frame'] for s in run['snapshots'] if any(s['efreg'])]
assert ef_nonzero
def info(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
out=dict(status='PASS_ISOLATED_SS31_ORIGINAL_DRIVER_REFERENCE',scope='Not full-game/hardware capture or acceptance of reconstructed PS1 audio.',recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),profile='original bank0 mixer; no common SE0; original five command88 overrides',positive_barriers=dict(preroll_frames=run['preroll_frames'],queue_headers_zero=8,loaded_flags=4,busy_high_byte_zero=True,dsp_words_verified=608,mixer_words_verified=6),first_notes=valid,wav=info(wav),audio=dict(format='PCM signed16 little-endian',channels=2,sample_rate_hz=44100,frames=len(pcm),seconds=len(pcm)/44100,first_nonzero_frame=int(nonzero[0]),peak=int(np.max(np.abs(pcm.astype(np.int32)))),rms=float(np.sqrt(np.mean(pcm.astype(float)**2))),nonzero_samples=int(np.count_nonzero(pcm)),clipped_samples=int(np.count_nonzero((pcm==32767)|(pcm==-32768)))),effect_outputs_nonzero_snapshot_frames=ef_nonzero,limits=['Original assets unchanged; reconstructed host loaded flags and command timing, not full Saturn game state.','Fresh GCC14.2 build of exact pinned source; not a claim of identical historical executable.','Audio comparison must align source-start offsets without silently time-warping or normalizing reference.'],harness=info(root/'toolchain/build/ssf_reference_harness'),inputs={p.name:info(p) for p in (root/'srwf-work/private/inputs/ss-f/files').iterdir()},source_verification=json.loads((root/'toolchain/source-verification.json').read_text()))
(root/'REFERENCE_VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
