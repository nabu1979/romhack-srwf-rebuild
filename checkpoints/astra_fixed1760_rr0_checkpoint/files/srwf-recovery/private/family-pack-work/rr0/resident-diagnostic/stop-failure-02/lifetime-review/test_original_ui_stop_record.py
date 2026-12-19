"""Original MAIN BGM hard-stop handler on synthetic post-owned-Stop records.
No original code bytes/disassembly or live RAM is serialized.
"""
from pathlib import Path
import sys,json,hashlib
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
C=0x80145820;CTX=0x80610000;H=0x80611000;PROG=0x80612000;TONE=0x80613000;TAB=0x80614000;REC=0x80150a90
rows=[]
for voice in range(24):
 m=native_flush.Native();m.r[28]=0x80145184
 m.put(0x801501f8,CTX);m.put(0x801501f0,1);m.put(0x80150a7a,1,2);m.put(0x80151284,24,1)
 m.put(0x8012d4fc,0);m.put(0x801512a9,1,1);m.put(0x80151272,128,2)
 m.put(0x801511ec,H);m.put(0x801511ac,PROG);m.put(0x80151234,TONE)
 m.put(H+24,127,1);m.put(PROG+1,127,1);m.put(PROG+4,64,1);m.put(TONE+2,127,1);m.put(TONE+3,64,1)
 for v in range(24):m.put(REC+54*v+16,0xffff,2)
 r=REC+54*voice;m.put(r+16,0,2);m.put(r+24,1,2);m.put(r+6,0x4567,2)
 m.put(CTX+0x26,1,1);m.put(CTX+0x98,0x20)
 for ch in range(16):m.put(CTX+96+2*ch,127,2)
 m.put(C+0x14b,0x81,1);m.put(C+0x14c,0,2);m.put(C+0x14e,1,2);m.put(C+0x149,0,1)
 m.put(0x8015130c,0x1000);m.put(0x80151300,1,2);m.put(0x8012d0bc,1);m.put(0x8012d0c0,0xffffffff);m.put(0x8012d0c4,TAB);m.put(TAB,0x1000);m.put(TAB+4,0x100)
 before=bytes(m.mem[(r&0x1fffffff):(r&0x1fffffff)+54])
 first=m.run(0x80054d24)
 assert m.get(C+0x14b,1)==0x83
 m.put(C+0x14b,0x84,1) # independently exercise authenticated paused/hardStop branch
 n=m.run(0x80054d24)
 after=bytes(m.mem[(r&0x1fffffff):(r&0x1fffffff)+54])
 assert before==after and not m.io
 assert m.get(C+0x14b,1)==0x80 and m.get(C+0x14c,2)==0xffff and m.get(C+0x14e,2)==0xffff, (n,hex(m.get(C+0x14b,1)),hex(m.get(C+0x14c,2)),hex(m.get(C+0x14e,2)), [hex(x)for x in [0x80054da8,0x800fb898,0x800f72b4,0x80101738]if x in m.executed])
 rows.append(dict(voice=voice,fade_request_instructions=first,hard_stop_instructions=n,released_record_unchanged=True,native_queue_only=True,spu_stores=0))
r=dict(status='PASS_ORIGINAL_MAIN_HARDSTOP_POST_RELEASE_RECORD_24',executable_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),cases=rows,limits=['Actual original MAIN playingStop state0x81→fade0x83, then independent pausedstate0x84 hardStop/volume/SeqClose/VabClose instructions, synthetic native lookup/allocator geometry','Post-owned-Stop voice record is already inactive; this is not complete changed resident callback execution','No GUI input command bytes, sound/audio/core timing or actual allocator preemption claim'])
(P/'original-ui-stop-record-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
