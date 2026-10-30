"""Original native VAB free / SeqClose effects on synthetic RAM, not runtime audio.
Reports hashes/counts/booleans only, never original code bytes or disassembly.
"""
from pathlib import Path
import sys,json,hashlib,struct
P=Path(__file__).resolve().parent;ROOT=P.parents[5]
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
Native=native_flush.Native
CTX=0x80610000;H=0x80611000;PROG=0x80612000;TONE=0x80613000;REC=0x80150a90
rows=[]
for owner in range(5):
 for voice in (0,15,16,23):
  for tracks in (0,1,3):
   m=Native();m.r[28]=0x80145184
   m.put(0x801501f8+owner*4,CTX);m.put(0x801501f0,31);m.put(0x80150a7a,tracks,2)
   m.put(0x80151284,24,1);m.put(0x8012d4fc,0);m.put(0x801512a9,1,1);m.put(0x80151272,128,2)
   m.put(0x801511e8+4,H);m.put(0x801511a8+4,PROG);m.put(0x80151230+4,TONE)
   m.put(H+24,127,1);m.put(PROG+1,127,1);m.put(PROG+4,64,1);m.put(TONE+2,127,1);m.put(TONE+3,64,1)
   for v in range(24):m.put(REC+54*v+16,0xffff,2)
   # Exact post-sov_stop values: metadata retained, state/pitch/on indicator0.
   r=REC+54*voice;m.put(r+16,owner,2);m.put(r+24,1,2)
   m.put(0x80151188,1<<voice);m.put(0x80150a80,0)
   for t in range(max(tracks,1)):
    m.put(CTX+176*t+0x26,1,1);m.put(CTX+176*t+0x98,0x2045)
    m.put(CTX+176*t+0x22,0x44,1)
    for ch in range(16):m.put(CTX+176*t+96+2*ch,127,2)
   before=bytes(m.mem[(r&0x1fffffff):(r&0x1fffffff)+54])
   n=m.run(0x800f72b4,(owner,))
   after=bytes(m.mem[(r&0x1fffffff):(r&0x1fffffff)+54])
   assert before==after and not m.io
   assert m.get(0x801501f8+owner*4)==CTX and m.get(0x80151188)&(1<<voice)
   rows.append(dict(kind='same_VAB_SeqClose',owner=owner,voice=voice,tracks=tracks,instructions=n,captured_record_preserved=True,spu_stores=0,koff_still_queued=True))
free_rows=[]
for vab in list(range(16))+[16,0xffff]:
 for state in (0,1,2):
  m=Native();m.r[28]=0x80145184;tab=0x80614000;address=0x1000+vab*0x100
  m.put(0x8012d0bc,1);m.put(0x8012d0c0,0xffffffff);m.put(0x8012d0c4,tab)
  m.put(tab,address);m.put(tab+4,0x100);m.put(0x80151300,8,2)
  if vab<16:m.put(0x801512a8+vab,state,1);m.put(0x80151308+4*vab,address)
  n=m.run(0x80101738,(vab,));success=vab<16 and state==1
  assert m.get(0x80151300,2)==(7 if success else 8)
  assert m.get(tab)==(address|0x80000000 if success else address)
  if vab<16:assert m.get(0x801512a8+vab,1)==(0 if success else state)
  assert not m.io
  free_rows.append(dict(kind='VAB_close',id=vab,state=state,instructions=n,freed=success,spu_stores=0))
occupied_rows=[]
for vab in list(range(16))+[0xffff]:
 for state in (1,2):
  m=Native();m.r[28]=0x80145184;m.put(0x8012d010,1)
  for v in range(16):
   m.put(0x801512a8+v,state,1);m.put(0x80151308+4*v,0x1000+0x100*v);m.put(0x801511e8+4*v,0x80620000+0x100*v)
  before=bytes(m.mem[0x1512a8:0x151348])+bytes(m.mem[0x1511e8:0x151228])
  n=m.run(0x80101b38,(0x80630000,vab))
  after=bytes(m.mem[0x1512a8:0x151348])+bytes(m.mem[0x1511e8:0x151228])
  assert m.r[2]==0xffffffff and before==after and not m.io
  occupied_rows.append(dict(kind='occupied_VAB_open_rejected',id=vab,state=state,instructions=n,allocation_identity_preserved=True,spu_stores=0))
direct_calls=[]
original=native_flush.EXE.read_bytes()
for offset in range(2048,len(original)-3,4):
 pc=0x80010000+offset-2048;word=struct.unpack_from('<I',original,offset)[0]
 if word>>26==3 and (((pc+4)&0xf0000000)|((word&0x3ffffff)<<2))==0x80101738:direct_calls.append(pc)
assert direct_calls==[0x800541b8,0x800545f4,0x800548e8,0x800549c8,0x80054dfc,0x800556f0,0x80055fc4]
out=dict(status='PASS_NATIVE_VAB_FREE_AND_SAME_BANK_SEQCLOSE',seq_cases=len(rows),direct_vab_close_jals=[hex(x)for x in direct_calls],vab_cases=len(free_rows),occupied_open_cases=len(occupied_rows),executable_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),cases=rows+free_rows+occupied_rows,limits=['Original instruction subset on synthetic8MiBRAM; no cycle/audio/runtime claim','Synthetic valid sameVAB lookup tables exercise original volume helper; postStop record remains identical while shadow volumes/dirty may change','VAB allocator coalescing is skipped using synthetic maxindex-1, actual free mark/loadedflag/count path executes','VAB Close performs no SPU quiet check; delayed free requires allocation identity, not idalone'])
(P/'native-bank-close-results.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],len(rows),len(free_rows),len(occupied_rows))
