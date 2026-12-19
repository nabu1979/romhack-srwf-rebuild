"""Original-only BGM queue/type5/native-ramp instruction characterization.
Synthetic native setup, no resident init or custom callback substitution.
"""
from pathlib import Path
import hashlib
import json
import sys

P=Path(__file__).resolve().parent;D=P.parent
sys.path.insert(0,str(D/'tests'))
import test_resident as t
C=0x80145820


def state(m):
 return dict(command_state=m.get(C+0x14b,1),queue_count=m.get(C+0x149,1),
             command_delay=m.get(C+0xa,2),flags=m.get(t.CTX+0x98),
             amount=t.signed(m.get(t.CTX+0x48,2),16),frames=m.get(t.CTX+0x9c),
             native_volume=[m.get(t.CTX+0x5c,2),m.get(t.CTX+0x5e,2)],
             owner_stop_calls=m.native_counts.get(0x800fb898,0),
             seq_close_calls=m.native_counts.get(0x800f72b4,0))


def main():
 rows=[]
 for amount in(0,127):
  m=t.RRVM(D/'failure-01/build-compact9-envx');t.fixture(m)
  m.put(C+0x10,C+0x18);m.put(C+0x14,C+0x18);m.put(C+0x149,0,1);m.put(C+0x14b,0x81,1)
  m.put(C+0x14c,0,2);m.put(C+0x14e,1,2);m.put(C+0xa,0,2)
  assert m.call(0x800fea48,(0,1,0,36,127,64),align=4)>0
  m.call(0x800fdcc8,align=4)
  assert m.call(0x80054258,(0x05010000|amount,),align=4)==1
  m.call(0x80054308,align=4);after=state(m)
  before=[m.get(t.REC+i,1)for i in range(54)]
  for _ in range(3):
   m.call(0x800fabe8,(0,0),align=4);m.call(0x80054308,align=4)
  final=state(m);diff=[i for i in range(54)if before[i]!=m.get(t.REC+i,1)]
  assert after['flags']&0x20
  if amount==127:assert final['native_volume']==[124,124]
  else:assert final['native_volume']==[127,127]
  assert final['owner_stop_calls']==final['seq_close_calls']==0
  rows.append(dict(fade_amount=amount,after_queue_dispatch=after,after3_native_ramps=final,
                   record_offsets_changed_by_native_ramp=diff))
 report=dict(status='PASS_ORIGINAL_TYPE5_QUEUE_DISPATCH_NATIVE_RAMP_CHARACTERIZATION',cases=rows,
             original_sha256=hashlib.sha256(m.original).hexdigest(),
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual original instruction paths with synthetic native context/bank and supplied commands; no original GUI command bytes observed.',
                     'No resident init, actual GUI/audio/timing/WCET acceptance, media writes or state exports.'])
 (P/'native-ingress.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
