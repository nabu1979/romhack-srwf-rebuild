"""Bounded real allocator reuse after serial menu-SE episodes during UI fade.
No direct voice/epoch/allocator-state forcing. Actual original KeyOn, tick,
Flush, foreign owner Stop, BGM ring and MAIN dispatcher instructions execute.
"""
from pathlib import Path
import hashlib
import json
import sys

P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import reproduce as r
e=r.e;t=r.t;D=r.D


def main(base=None):
 global m,q
 build=D/'failure-01/build-compact9-envx'
 if base is None:
  ofs=e.compile_offsets(build,P/'reuse-offsets')
  t.RRVM=e.d.DiagnosisVM
  m=t.boot(build,4,ofs);e.attach(m)
  for i in range(9):m.tick_number=i+1;m.tick(4)
 else:m=base
 q=m.clone();r.menu_bank0(q);r.ingress_fixture(q)
 assert q.call(r.QUEUE,(0x0501007f,),align=4)==1
 q.call(r.MAIN,align=4)
 episodes=[];reuse=None
 for episode in range(24):
  held=e.pending(q);before=r.snapshot(q)
  mask=q.call('f_native_keyon',(4,0,0,36,127,64),align=4)
  assert mask>0 and not mask&(mask-1)
  voice=mask.bit_length()-1
  assigned=r.snapshot(q)
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
  after_tick=r.snapshot(q)
  entry=dict(episode=episode+1,voice=voice,held_before=held,reused_held_voice=voice in held,
             before=before,after_assignment_before_Flush=assigned,after_ordinary_callback=after_tick)
  episodes.append(entry)
  print('EPISODE',episode+1,voice,held,after_tick['state']['rra_errors'],flush=True)
  if voice in held:
   reuse=entry
   break
  assert not q.diag()['fault'] and not q.lpr()['fault']
  q.call('f_native_stop',(4,),align=4)
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
 assert reuse is not None,'Actual allocator never reused a held physical voice in24serial episodes'
 for _ in range(24):
  if q.lpr()['fault']:break
  q.tick_number+=1;q.tick(4);q.call(r.MAIN,align=4)
 final=r.snapshot(q)
 assert not final['state']['native_fault'] and not final['state']['layer_unresolved'] and not final['state']['layer_dropped']
 reproduced=bool(reuse['after_ordinary_callback']['state']['rra_errors'])
 if reproduced:assert final['rrd']['fault'] and final['state']['strict_failure']==2
 else:assert not final['rrd']['fault'] and not final['lpr']['fault'] and final['pending']
 report=dict(status='REPRODUCED_OWNER4_CONSUMED_RELEASE_REUSE_FAULT' if reproduced else 'NEGATIVE_OWNER4_UNCONSUMED_RELEASE_REUSE_HELD_WITHOUT_ERROR',
             resident_sha256=q.meta['resident_sha256'],candidate_identity=q.meta['candidate_identity'],
             source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             episodes=episodes,final=final,transitions=q.transitions,
             native_counts={hex(k):v for k,v in q.native_counts.items()},
             limits=['Owner4 is a legal native foreign control, NOT actual menu-SE owner33. See owner33.py for the exact SE frontend reproduction.',
                     'Bounded serial native owner4/VAB0 episodes with real allocator choices, actual type5 fade queue, native MAIN dispatcher, ordinary ticks/Flush, and actual linked corrected984 code.',
                     'Synthetic native VAB/context fixtures, explicit positive-release ENVX and instruction-supplied ticks; no actual GUI/audio/host-timing equivalence.',
                     'No frozen source/build/media mutation, allocator metadata forcing, foreign token recapture, state export or upload.'])
 (P/'reuse-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(report['status'],final,flush=True)


if __name__=='__main__':
 (P/'reuse-offsets').mkdir(exist_ok=True)
 main()
