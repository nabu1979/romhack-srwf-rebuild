"""Authenticated original F Stop/Close bodies on synthetic 8MiB RAM.
No ROM/BIOS bytes or disassembly are serialized. Not cycle/audio execution.
"""
from pathlib import Path
import sys,json,hashlib
P=Path(__file__).resolve().parent; ROOT=P.parents[5]
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
Native=native_flush.Native
CTX=0x80610000;REC=0x80150a90;ON=0x80150a80;OFF=0x80151188
rows=[]
for owner in range(5):
 for tracks in (0,1,3):
  for voice in (0,15,16,23):
   m=Native();m.r[28]=0x80145184
   m.put(0x801501f8+owner*4,CTX);m.put(0x801501f0,31)
   m.put(0x80150a7a,tracks,2);m.put(0x80151284,24,1);m.put(0x8012d4fc,0)
   m.put(ON,1<<voice);m.put(OFF,0)
   for v in range(24):
    m.put(REC+54*v+16,0xffff,2)
   m.put(REC+54*voice+16,owner,2)
   m.put(REC+54*voice+24,2,2) # distinct VAB: volume helper skips synthetic voice
   m.put(REC+54*voice,1,2);m.put(REC+54*voice+4,0x1111,2);m.put(REC+54*voice+29,1,1)
   for t in range(max(tracks,1)):
    m.put(CTX+176*t+0x26,1,1);m.put(CTX+176*t+0x98,0x2045)
    m.put(CTX+176*t+0x22,0x44,1)
   n=m.run(0x800f72b4,(owner,))
   assert m.get(0x801501f8+owner*4)==CTX
   assert m.get(0x801501f0)==31&~(1<<owner)
   assert m.get(OFF)&(1<<voice) and not m.get(ON)&(1<<voice)
   assert not m.io, 'Stop/Close must not be mistaken for direct SPU commit'
   assert m.get(REC+54*voice,2)==0 and m.get(REC+54*voice+4,2)==0
   for t in range(tracks):
    assert m.get(CTX+176*t+0x98)==0 and m.get(CTX+176*t+0x22,1)==0xff
   rows.append(dict(owner=owner,tracks=tracks,voice=voice,instructions=n,pointer_retained=True,owner_active_cleared=True,koff_only_queued=True,spu_stores=0))
out=dict(status='PASS_ORIGINAL_CLOSE_SYNTHETIC_POSTCONDITIONS',cases=len(rows),executable_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),observations=rows,limits=['Authenticated original instruction subset executed on synthetic 8MiB RAM; no GUI/game runtime/audio/cycle claim','Synthetic distinct VAB makes original per-voice volume helper skip; native matching-owner stop body executes','Close retains context pointer: pointer-null is not a valid postcondition','Queued KOFF and native Close completion do not prove SPU consumption or bank silence'])
(P/'native-close-results.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],len(rows))
