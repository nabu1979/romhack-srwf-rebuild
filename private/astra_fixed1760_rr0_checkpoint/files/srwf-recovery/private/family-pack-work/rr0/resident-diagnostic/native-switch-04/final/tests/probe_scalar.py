"""Exact linked diagnostic classification, intentionally controlled scalar fixtures.
No game/UI/media, live state or bank-free qualification. New outputs only.
"""
from pathlib import Path
import hashlib,json,sys
P=Path(__file__).resolve().parent;D=P.parents[2]
sys.path.insert(0,str(D/'tests'))
import test_resident as t
B=P.parent/'build-compact9';meta=json.loads((B/'build.json').read_text())
assert meta['resident_sha256']=='f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258'
ofs=json.loads((D/'main-pump-03/queue-gate/tests/offsets.json').read_text())
FIELDS='sequence phase frame generation reasons dirty tracked force state bank_ready generic_pending native_busy errors rra_state consumed releases'.split()
def probe(q,symbol):
 row=dict(zip(FIELDS,[q.get(q.sy[symbol]+4*i)for i in range(16)]))
 assert row['sequence']%2==0 and row['phase']in(0x52010000,0x52010001)
 return row
rows=[]
for i,(pin,unknown,dirty,tracked,force,generic,busy,reason)in enumerate([
 (0,0,0,0,0,0,1,1),(1,1,0,0,0,0,1,2),
 (1,0,1<<23,0,0,0,1,4),(1,0,0,1<<23,0,0,1,8),
 (1,0,0,0,1<<23,0,1,16),(1,0,0xffffff,0xffffff,0xffffff,0,1,28),
 (1,0,0,0,0,0,0,0),(1,0,0,0,0,1<<5,1,0),
 (1,0,0,0,0,0,1,0)]):
 q=t.RRVM(B);q.offsets=ofs
 # Deliberate scalar fixtures classify every gate, including inconsistent orphan
 # masks as a diagnostic negative. They are NOT alleged reachable production.
 a=q.sy['rrd_sidecar'];d=q.sy['rrd_diagnostics']
 q.put(a+ofs['a.pinned'],pin,1);q.put(a+ofs['a.unknown_force'],unknown,1)
 q.put(a+ofs['a.dirty_mask'],dirty)
 for v in range(24):
  q.put(a+ofs['a.slots']+v*ofs['slot.size']+ofs['s.tracked'],tracked>>v&1,1)
  q.put(a+ofs['a.slots']+v*ofs['slot.size']+ofs['s.force_pending'],force>>v&1,1)
 q.put(d,1);q.put(d+8,2);q.put(d+32,1);q.put(d+36,1);q.put(d+48,1)
 q.put(q.sy['rbg_diagnostics'],generic);q.put(0x8012d010,busy)
 # lpr is deliberately uninitialized so service cannot allocate/free; capture
 # and the exact unchanged MAIN blocked predicate still execute.
 assert q.get(q.sy['status']+28,1)==0
 blocked=bool(generic or pin)
 q.hooks[q.sy['rmp_native_main_original']]=lambda m:m.stub_return(0)
 assert q.call('rmp_native_main_wrapper',align=4)==0
 p=probe(q,'rmp_latest');assert(p['reasons'],p['dirty'],p['tracked'],p['force'])==(reason,dirty,tracked,force)
 assert p['native_busy']==busy and p['generic_pending']==generic and p['generation']==2
 assert p['bank_ready']==int(pin and not(unknown or dirty or tracked or force))
 old=q.bytes(q.sy['rmp_last_blocked'],64)
 if blocked:
  assert probe(q,'rmp_last_blocked')['phase']==0x52010000
 else:assert old==bytes(64)
 # Actual wrapper ABI: allow pre-MAIN through, then simulate a native body
 # that establishes a retained close. Its post result must not count as a
 # skipped native body or replace last actual pre-MAIN blocked capture.
 q.put(a+ofs['a.pinned'],0,1);q.put(q.sy['rbg_diagnostics'],0)
 def establish_post_block(m):
  m.put(a+ofs['a.pinned'],1,1);m.stub_return(0)
 q.hooks[q.sy['rmp_native_main_original']]=establish_post_block
 assert q.call('rmp_native_main_wrapper',align=0)==0
 assert probe(q,'rmp_latest')['phase']==0x52010001
 assert q.bytes(q.sy['rmp_last_blocked'],64)==old,'post result is ignored, so it must not overwrite last actual blocked branch'
 assert not q.native_counts.get(0x80101738,0) and not q.load_hazards
 rows.append(dict(case=i,pin=pin,unknown=unknown,dirty=dirty,tracked=tracked,force=force,generic=generic,native_busy=busy,blocked=blocked,probe=p,instructions=q.calls[-2]['instructions']))
r=dict(status='PASS_9_LINKED_ALL24_DIAGNOSTIC_CLASSIFICATIONS',resident_sha256=meta['resident_sha256'],cases=rows,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),limits=['Deliberate own scalar fixtures, including unreachable orphan negatives; no causal production reproducer','Actual linked capture/rra_bank_ready/MAIN blocked predicate; no live RAM, GUI, media or free acceptance','Even sequence plus exact phase tag checked; post-MAIN cannot replace last pre-MAIN blocked snapshot'])
(P/'probe-scalar.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
