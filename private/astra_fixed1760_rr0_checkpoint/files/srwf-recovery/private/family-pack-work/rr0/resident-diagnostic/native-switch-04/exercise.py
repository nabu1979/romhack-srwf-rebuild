"""Bounded gen2 stable-boundary masks, one eligible gate/release, queued switch.
No full-score run, no metadata-only bank release, no behavior/source changes.
"""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent
D=P.parent
sys.path.insert(0,str(D/'failure-diagnosis'));sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t


def snapshot(q,label):
 slots=[dict(voice=v,tracked=q.slot(v,'s.tracked',1),force=q.slot(v,'s.force_pending',1),
             koff=q.slot(v,'s.koff_consumed',1),phase=q.slot(v,'s.phase',1),note=q.slot(v,'s.note',8))for v in range(24)]
 tracked=sum(1<<s['voice']for s in slots if s['tracked']);force=sum(1<<s['voice']for s in slots if s['force'])
 koff=sum(1<<s['voice']for s in slots if s['koff']);dirty=q.adapter('dirty_mask')
 pinned=q.adapter('pinned',1);unknown=q.adapter('unknown_force',1)
 ready=q.call('rra_bank_ready',(q.sy['rrd_sidecar'],),align=0)
 expected=int(bool(pinned and not unknown and not dirty and not(tracked|force)))
 assert ready==expected,(label,ready,expected)
 assert not((tracked|force)&~dirty),(label,hex(tracked),hex(force),hex(dirty))
 return dict(label=label,tracked_mask=tracked,force_mask=force,koff_mask=koff,dirty=dirty,
             bank_ready=ready,pinned=pinned,unknown=unknown,errors=q.adapter('errors'),failed=q.adapter('failed',1),
             rrd=q.diag(),lpr=q.lpr(),slots=slots)


def run(q):
 rows=[snapshot(q,'fresh_second_bind')]
 assert rows[-1]['tracked_mask']==rows[-1]['force_mask']==rows[-1]['dirty']==0
 for _ in range(8):q.tick(4);q.call(r.MAIN,align=4)
 rows.append(snapshot(q,'gen2_original_source_onsets'))
 # Source-derived eligible record9 event through actual strict callback. The
 # helper freezes source dispatch only; ordinary native Flush/tails continue.
 v,note=t.inject_rr0(q,4);rows.append(snapshot(q,'gen2_eligible_commit'))
 t.invoke_io(q,'off',(q.diag()['generation'],note),4)
 rows.append(snapshot(q,'gen2_musical_gate'))
 q.tick(4);rows.append(snapshot(q,'gen2_actual_ordinary_Flush_consumed'))
 # Explicit conservative terminal observation, not ADPCM emulation: the two
 # eligible nonrepeat samples fit within20000 SPU samples at their pinned pitch.
 q.advance(20000*768);q.spu.endx|=1<<v;q.call('rrd_service',align=0)
 assert q.adapter('releases')==1
 rows.append(snapshot(q,'gen2_natural_release_ENDX_observation'))
 t.stop_close(q,4);rows.append(snapshot(q,'gen2_Stop_Close_VabClose_ingress'))
 assert q.call(r.QUEUE,(0x0300194d,),align=4)==1
 for i in range(8):
  q.advance(16000);q.tick(4)
  rows.append(snapshot(q,'gen2_switch_after_tail_'+str(i+1)))
  q.call(r.MAIN,align=4)
  rows.append(snapshot(q,'gen2_switch_after_MAIN_'+str(i+1)))
  if not q.diag()['bound']:break
 assert q.get(0x801512a9,1)==0 and not q.diag()['bound'] and not q.adapter('pinned',1)
 assert q.native_counts.get(0x80101738,0)==1
 assert q.get(r.C+0x149,1)==0
 assert all(not x['errors'] and not x['failed'] and not x['unknown'] for x in rows)
 report=dict(status='PASS_BOUNDED_GEN2_GATE_RELEASE_QUEUED_SWITCH_FLAGS_DIRTY_INVARIANT',
             resident_sha256=q.meta['resident_sha256'],candidate_identity=q.meta['candidate_identity'],cases=rows,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             actual_map=dict(base=q.sy['rrd_sidecar'],slots=q.sy['rrd_sidecar']+q.offsets['a.slots'],stride=q.offsets['slot.size'],
                             dirty=q.sy['rrd_sidecar']+q.offsets['a.dirty_mask'],pinned=q.sy['rrd_sidecar']+q.offsets['a.pinned'],
                             failed=q.sy['rrd_sidecar']+q.offsets['a.failed'],unknown=q.sy['rrd_sidecar']+q.offsets['a.unknown_force']),
             limits=['Actual09a9 init/Play, Stop-only quiet/unpin and real second Play/gen2 validation, original source-start onsets, strict callback, ordinary Flush/native lifecycle/queued MAIN instructions.',
                     'One source-derived eligible note and an explicitly supplied terminal ENDX after conservative20000 samples; synthetic RAM/SPU/timer/native lookup fixtures, not actual GUI or full-song emulation.',
                     'Tracked/force masks checked only at completed stable call boundaries; koff residues alone are not hazards. No dirty0 shortcut, source fix, media/GUI/export/state/repository change.',
                     'Actual media04 dirty read provenance/all24flags unavailable, so this bounded pass does not identify the observed GUI stall cause.'])
 (P/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],rows[-1],flush=True)
 return report
