"""Focused actual-linked quiet fallback, plus unchanged39 and ENVX suites.
No runtime source/media writes. Negative native-mask injections are explicitly
adversarial inputs; positive cases use original SE and ordinary Flush paths.
"""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent;D=P.parents[2]
sys.path.insert(0,str(D/'failure-diagnosis'));sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t
SE_ON=0x800ff10c;SE_OFF=0x800ff1f8


def clean(m):
 assert not m.adapter('errors') and not m.adapter('failed',1) and not m.diag()['fault'] and not m.lpr()['fault'],r.snapshot(m)


def tick(m,n=1,advance=0):
 for _ in range(n):
  m.tick_number+=1
  if advance:m.advance(advance)
  m.tick(4)
  m.call(r.MAIN,align=4)


def prepare(base,consumed):
 q=base.clone();e.attach(q)
 for i in range(9):q.tick_number=i+1;q.tick(4)
 r.menu_bank0(q);r.ingress_fixture(q)
 assert q.call(r.QUEUE,(0x0501007f,),align=4)==1;q.call(r.MAIN,align=4)
 for episode in range(48):
  eligible=[v for v in e.pending(q)if bool(q.slot(v,'s.koff_consumed',1))==consumed]
  mask=q.call(SE_ON,(0,0,36,0,127,127),align=4);assert mask>0 and not mask&(mask-1)
  v=mask.bit_length()-1
  assert q.get(t.REC+54*v+16,2)==33 and q.get(t.REC+54*v+24,2)==0
  if v in eligible:
   assert q.call('lpr_set_bound',(0,),align=0)==0
   return q,v,episode+1
  tick(q);clean(q)
  q.call(SE_OFF,(0,0,36),align=4);tick(q);clean(q)
 raise AssertionError('No actual allocator reuse of requested old-hazard phase')


def held(m,v):
 clean(m);assert m.slot(v,'s.force_pending',1) and m.adapter('dirty_mask')&(1<<v)
 assert m.get(0x801512a9,1)==1 and m.adapter('pinned',1)


def final_on_input(m,bit):
 # The original Flush filters contradictory RAM masks. Inject an explicitly
 # adversarial final a1 at its actual KON-helper JAL instead, so the existing
 # producer really observes ON in the intended Flush. No code is patched.
 def once(q):
  assert q.r[4]==1
  q.r[5]|=bit
  q.hooks.pop(q.pc)
  q.step()
 m.hooks[0x800fe0a8]=once


def focussed(base,consumed):
 rows=[];q,v,episodes=prepare(base,consumed)
 prefix='consumed'if consumed else'unconsumed'
 held(q,v);before=r.snapshot(q)
 tick(q,3,16000);held(q,v)
 assert q.spu.pending_on&(1<<v)==0
 active=q.clone()
 rows.append(dict(case=prefix+'_foreign_metadata_and_new_KON_positive_ENVX_WAIT',voice=v,episodes=episodes,
                  before=before,after=r.snapshot(q)))
 # Actual SE off: first RAM KOFF pending must not clear anything before Flush.
 q.call(SE_OFF,(0,0,36),align=4);q.call('rrd_service',align=0);held(q,v)
 tick(q,3,16000);held(q,v)
 rows.append(dict(case=prefix+'_actual_SEoff_consumed_positive_ENVX_retains',voice=v,after=r.snapshot(q)))
 q.spu.hold_release=False
 tick(q,4,16000);clean(q)
 assert not q.slot(v,'s.force_pending',1) and not q.adapter('dirty_mask')&(1<<v)
 rows.append(dict(case=prefix+'_actual_SEoff_Flush_warm8_ENVX0_clears_old_hazard',voice=v,after=r.snapshot(q)))
 # Source progression resumes without any generic error latch or new session.
 old=q.lpr()['source_steps'];assert q.call('lpr_set_bound',(1,),align=0)==0
 tick(q,2);clean(q);assert q.lpr()['source_steps']>old
 rows.append(dict(case=prefix+'_resume_source_progress_after_foreign_quiet',source_steps=q.lpr()['source_steps']))
 # Explicit native Stop/Close/free are still bounded and retain until own quiet.
 t.stop_close(q,4);t.quiet(q,4);t.pump_main(q,4)
 assert q.get(0x801512a9,1)==0 and not q.diag()['bound'] and q.diag()['vab_closed']
 rows.append(dict(case=prefix+'_Stop_SeqClose_deferredVabClose_actual_MAIN_free_after_foreign_quiet',after=r.snapshot(q)))
 # Stationary counter is not positive time proof, even with physical ENVX0.
 a=active.clone();a.timer_stationary=a.ticks&65535;a.call(SE_OFF,(0,0,36),align=4);a.spu.hold_release=False
 tick(a,5,16000);held(a,v)
 rows.append(dict(case=prefix+'_stationaryCOUNT_ENVX0_retains',voice=v,after=r.snapshot(a)))
 # Pending native KOFF, no ordinary Flush => no global consumption witness.
 a=active.clone();a.call(SE_OFF,(0,0,36),align=4);a.spu.hold_release=False
 for _ in range(3):a.advance(16000);a.call('rrd_service',align=0)
 held(a,v)
 rows.append(dict(case=prefix+'_native_pending_OFF_without_Flush_retains',voice=v))
 # Explicit adversarial native-mask inputs: OFF and ON in the same Flush cannot
 # authenticate a final Off, even when the supplied ENVX observation is zero.
 a=active.clone();a.call(SE_OFF,(0,0,36),align=4)
 final_on_input(a,1<<v);a.spu.env_override[v]=0;a.spu.hold_release=False
 tick(a,4,16000);held(a,v)
 rows.append(dict(case=prefix+'_adversarial_sameFlush_OFF_ON_ENVX0_retains',voice=v))
 # A later separate ON serial also invalidates an already established baseline.
 a=active.clone();a.call(SE_OFF,(0,0,36),align=4);tick(a,2,16000);held(a,v)
 final_on_input(a,1<<v);a.spu.env_override[v]=0;a.spu.hold_release=False
 tick(a,4,16000);held(a,v)
 rows.append(dict(case=prefix+'_adversarial_new_ON_serial_ENVX0_retains',voice=v))
 return rows


def run(base):
 global focused_rows,dynamic_result,regression_rows
 focused_rows=[]
 for consumed in(True,False):
  focused_rows.extend(focussed(base,consumed));print('QUIET_FOCUS_PASS',consumed,flush=True)
 report=dict(status='PASS_QUIET_FALLBACK_LINKED_OWNER33_FOCUSED',cases=focused_rows,
             resident_sha256=base.meta['resident_sha256'],candidate_identity=base.meta['candidate_identity'],
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual original SE owner33 frontend, native allocator, native SEoff, BGM type5 queue/dispatcher, native ordinary ticks/Flush and separately linked quiet-fallback build.',
                     'Synthetic native bank/context fixtures and positive/zero ENVX observations; stationary COUNT and two mask-restart inputs are explicit negative host scenarios.',
                     'No metadata-only/newKON-positive handoff, foreign write, media emission, GUI, audio, DMA, DuckStation timing or WCET claim.'])
 (P/'focused.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(focused_rows),flush=True)
 import ui_fade_completion
 ui_fade_completion.actual_linked(base)
 dynamic_result=e.dynamic(base.clone(),40)
 assert dynamic_result['status']=='PASS_DYNAMIC_ENVX_POSITIVE_HOLD_ZERO_QUIET'
 dynamic_result.update(resident_sha256=base.meta['resident_sha256'],script_sha256=report['script_sha256'])
 (P/'dynamic-envx.json').write_text(json.dumps(dynamic_result,indent=2)+'\n');print('QUIET_BUILD_DYNAMIC_ENVX_PASS',flush=True)
 m=base.clone()
 for _ in range(8):m.tick(4)
 assert m.lpr()['source_steps']==66 and not m.lpr()['fault']
 regression_rows=[]
 for align in(0,4):regression_rows.extend(t.focused(m,align));print('OLD_FOCUSED_ALIGN_PASS',align,flush=True)
 regression_rows.append(t.prebind_foreign(m));regression_rows.append(t.prebind_native_generation(m))
 assert len(regression_rows)==39
 regression=dict(status='PASS_QUIET_FALLBACK_BUILD_39_LINKED_REGRESSIONS',cases=regression_rows,
                 resident_sha256=base.meta['resident_sha256'],candidate_identity=base.meta['candidate_identity'],
                 script_sha256=report['script_sha256'],baseline_test_sha256=hashlib.sha256((D/'tests/test_resident.py').read_bytes()).hexdigest(),
                 limits=report['limits'])
 (P/'regressions.json').write_text(json.dumps(regression,indent=2)+'\n');print(regression['status'],flush=True)
 return report,dynamic_result,regression
