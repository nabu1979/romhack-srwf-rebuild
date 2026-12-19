"""Exact original SE frontend (owner33) versus consumed old-bank release holds.
May take an already initialized in-memory branch; never serializes RAM.
"""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import reproduce as r
e=r.e;t=r.t
SE_ON=0x800ff10c
SE_OFF=0x800ff1f8


def run(base):
 global q
 q=base.clone();r.menu_bank0(q);r.ingress_fixture(q)
 assert q.call(r.QUEUE,(0x0501007f,),align=4)==1
 q.call(r.MAIN,align=4)
 episodes=[];reuse=None
 for episode in range(48):
  held=e.pending(q)
  consumed=[v for v in held if q.slot(v,'s.koff_consumed',1)]
  before=r.snapshot(q)
  mask=q.call(SE_ON,(0,0,36,0,127,127),align=4)
  assert mask>0 and not mask&(mask-1)
  voice=mask.bit_length()-1
  assert q.get(t.REC+54*voice+16,2)==33 and q.get(t.REC+54*voice+24,2)==0
  assigned=r.snapshot(q)
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
  after=r.snapshot(q)
  entry=dict(episode=episode+1,voice=voice,held_before=held,consumed_held_before=consumed,
             reused_consumed_hold=voice in consumed,before=before,
             after_native_SE_assignment_before_Flush=assigned,after_ordinary_callback=after)
  episodes.append(entry)
  print('OWNER33_EPISODE',episode+1,voice,consumed,after['state']['rra_errors'],flush=True)
  if voice in consumed:
   reuse=entry;break
  assert not q.diag()['fault'] and not q.lpr()['fault']
  q.call(SE_OFF,(0,0,36),align=4)
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
 assert reuse is not None,'No consumed release-hazard reuse within48 real serial SE episodes'
 for _ in range(24):
  if q.lpr()['fault']:break
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
 final=r.snapshot(q)
 assert reuse['after_ordinary_callback']['state']['rra_errors']>0
 assert final['rrd']['fault'] and final['state']['strict_failure']==2
 assert not final['state']['native_fault'] and not final['state']['layer_unresolved'] and not final['state']['layer_dropped']
 report=dict(status='REPRODUCED_ORIGINAL_SE_OWNER33_RELEASE_HANDOFF_FAULT',
             resident_sha256=q.meta['resident_sha256'],candidate_identity=q.meta['candidate_identity'],
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             actual_SE_entry=SE_ON,actual_SE_KeyOn_callsite=0x800ff1e0,
             episodes=episodes,final=final,transitions=q.transitions,
             limits=['Actual original SE frontend calls owner33 and native allocator, native SE off, type5 ring/dispatcher fade, ordinary callback/Flush and corrected984 linked code.',
                     'Synthetic native VAB/context lookup tables and explicit positive ENVX; controlled serial SE episodes, not actual GUI event command/audio/timing equivalence.',
                     'No direct physical voice, SVL epoch, or allocator metadata mutation. No RAM serialization, media/source changes, GUI, upload or repository action.'])
 (P/'owner33-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(report['status'],final,flush=True)
 return report


if __name__=='__main__':
 out=P/'owner33-offsets';out.mkdir(exist_ok=True)
 build=r.D/'failure-01/build-compact9-envx';ofs=e.compile_offsets(build,out)
 t.RRVM=e.d.DiagnosisVM
 base=t.boot(build,4,ofs);e.attach(base)
 for i in range(9):base.tick_number=i+1;base.tick(4)
 run(base)
