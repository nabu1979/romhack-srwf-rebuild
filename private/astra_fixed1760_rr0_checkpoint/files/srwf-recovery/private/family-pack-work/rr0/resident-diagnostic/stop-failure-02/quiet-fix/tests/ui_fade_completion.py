"""Exact original0501007F command completion, separate from explicit Stop APIs."""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent;D=P.parents[2]
sys.path.insert(0,str(D/'stop-failure-02'))
import reproduce as r
t=r.t


def state(q):
 return dict(bgm_state=q.get(r.C+0x14b,1),delay=q.get(r.C+0xa,2),queue_count=q.get(r.C+0x149,1),
             volumes=[q.get(t.CTX+0x5c,2),q.get(t.CTX+0x5e,2)],flags=q.get(t.CTX+0x98),
             native_stop=q.native_counts.get(0x800fb898,0),native_close=q.native_counts.get(0x800f72b4,0),
             native_vab_close=q.native_counts.get(0x80101738,0),loaded=q.get(0x801512a9,1))


def original_components():
 q=t.RRVM(P.parent/'build-compact9');t.fixture(q);r.ingress_fixture(q)
 q.call(r.QUEUE,(0x0501007f,),align=4);q.call(r.MAIN,align=4)
 rows=[dict(callback=0,**state(q))]
 for i in range(132):
  q.call(0x800fabe8,(0,0),align=4);q.call(r.MAIN,align=4)
  if i+1 in(1,126,127,128,129,132):rows.append(dict(callback=i+1,**state(q)))
 assert rows[-1]['bgm_state']==0x81 and rows[-1]['volumes']==[0,0]
 assert rows[-1]['native_stop']==rows[-1]['native_close']==rows[-1]['native_vab_close']==0
 report=dict(status='ORIGINAL_TYPE5_FADE_COMPLETES_TO_STATE81_NO_IMPLICIT_STOP_CLOSE_FREE',rows=rows,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Original queue/MAIN/ramp components execute under synthetic context; not yet actual linked ordinary-tick completion.'])
 (P/'ui-original-components.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],rows[-1],flush=True)
 return report


def actual_linked(base):
 import quiet_cases as c
 q,v,episode=c.prepare(base,True)
 assert q.call('lpr_set_bound',(1,),align=0)==0
 c.tick(q,3,16000);c.held(q,v)
 q.call(c.SE_OFF,(0,0,36),align=4);c.tick(q,3,16000);c.held(q,v)
 q.spu.hold_release=False;c.tick(q,4,16000);c.clean(q)
 assert not q.slot(v,'s.force_pending',1)
 rows=[dict(stage='after_foreign_quiet',**state(q),runtime=r.snapshot(q))]
 for _ in range(140):
  c.tick(q);c.clean(q)
  if q.get(r.C+0x14b,1)==0x81 and q.get(r.C+0xa,2)==0:break
 rows.append(dict(stage='after_original_MAIN_fade_completion',**state(q),runtime=r.snapshot(q)))
 assert rows[-1]['bgm_state']==0x81 and rows[-1]['volumes']==[0,0]
 assert rows[-1]['native_stop']==rows[-1]['native_close']==rows[-1]['native_vab_close']==0
 assert q.lpr()['bound']==1 and q.lpr()['source_steps']>rows[0]['runtime']['lpr']['source_steps']
 report=dict(status='PASS_ACTUAL_LINKED_FOREIGN_QUIET_THEN_ORIGINAL_UI_FADE_COMPLETION',rows=rows,
             resident_sha256=q.meta['resident_sha256'],actual_SE_reuse_episode=episode,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual original queue/MAIN plus ordinary native ticks/Flush and separately linked prototype.',
                     'UI Stop0501007F is observed fade-to-zero/state81, not implicit Stop/Close/free. Explicit lifecycle tests remain separate.',
                     'Synthetic native tables and explicit release ENVX; no actual GUI/audio/timing acceptance or media writes.'])
 (P/'ui-linked-completion.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],rows[-1],flush=True)
 return q,report


if __name__=='__main__':original_components()
