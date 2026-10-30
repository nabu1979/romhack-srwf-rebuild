"""Exact original regular MAIN frames versus selected-bank deferred cleanup.
Only new authored diagnostics and scalar/hash reports are written here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

P=Path(__file__).resolve().parent;D=P.parents[1]
sys.path.insert(0,str(D/'failure-diagnosis'));sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t
MAIN=0x80054308


def snapshot(q):
 return dict(lpr=q.lpr(),rrd=q.diag(),dirty=q.adapter('dirty_mask'),pinned=q.adapter('pinned',1),
             errors=q.adapter('errors'),failed=q.adapter('failed',1),unknown=q.adapter('unknown_force',1),
             native_busy=q.get(0x8012d010),loaded=q.get(0x801512a9,1),vab_count=q.get(0x80151300,2),
             native_free_calls=q.native_counts.get(0x80101738,0),selected_pinned=q.get(q.sy['player']+q.offsets['selected.pinned'],1))


def stopped(base,stationary=False):
 q=base.clone();r.ingress_fixture(q)
 if stationary:q.timer_stationary=q.ticks&65535
 t.stop_close(q,4)
 # Ordinary IRQ/tails only: no API retry/helper/MAIN pump after the ingress.
 for _ in range(5):q.advance(16000);q.tick(4)
 return q


def causal(base,new):
 rows=[];q=stopped(base);before=snapshot(q)
 assert before['dirty']==0 and not before['errors'] and not before['failed'] and not before['unknown']
 assert before['loaded']==before['pinned']==1 and before['rrd']['seq_closed']==before['rrd']['vab_deferred']==before['rrd']['stop_requested']==1
 for _ in range(8):q.call(MAIN,align=4)
 after=snapshot(q)
 if new:
  assert after['native_free_calls']==before['native_free_calls']+1 and after['loaded']==0
  assert after['pinned']==after['rrd']['bound']==after['selected_pinned']==0 and after['vab_count']==before['vab_count']-1
 else:
  assert after['native_free_calls']==before['native_free_calls'] and after['loaded']==after['pinned']==1
 rows.append(dict(case='regular_original_MAIN_frames_only_after_tail_quiet',before=before,after=after))
 if new:
  q=stopped(base);q.put(0x8012d010,0);before=snapshot(q)
  for _ in range(5):q.call(MAIN,align=4)
  held=snapshot(q);assert held['loaded']==held['pinned']==1 and held['native_free_calls']==before['native_free_calls']
  q.put(0x8012d010,1);q.call(MAIN,align=4);after=snapshot(q)
  assert after['loaded']==after['pinned']==0 and after['native_free_calls']==before['native_free_calls']+1
  rows.append(dict(case='native_busy0_MAIN_defers_then_busy1_MAIN_frees_once',before=before,held=held,after=after))
  q=stopped(base,True);before=snapshot(q)
  for _ in range(8):q.call(MAIN,align=4)
  after=snapshot(q);assert after['loaded']==after['pinned']==1 and after['native_free_calls']==before['native_free_calls']
  rows.append(dict(case='stationaryCOUNT_MAIN_bounded_bank_retained',before=before,after=after))
 return rows


def main():
 global m,rows
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
 ap.add_argument('--new',action='store_true');args=ap.parse_args();build=args.build.resolve();out=args.out.resolve()
 assert P==out or P in out.parents
 out.mkdir(parents=True,exist_ok=True)
 ofs=e.compile_offsets(build,out);t.RRVM=e.d.DiagnosisVM
 m=t.boot(build,4,ofs)
 for _ in range(8):m.tick(4)
 rows=causal(m,args.new)
 report=dict(status='PASS_REGULAR_MAIN_PUMP_CLEANUP'if args.new else'REPRODUCED_71E6_NO_REGULAR_MAIN_PUMP_STALL',
             resident_sha256=m.meta['resident_sha256'],candidate_identity=m.meta['candidate_identity'],cases=rows,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual linked resident plus authenticated original MAIN0x80054308 and native lifecycle/Flush instructions.',
                     'After ingress Stop/Close/VabClose, cleanup drive uses ordinary ticks then regular MAIN frames only, no API retry or direct service call.',
                     'Synthetic RAM/native bank/context/SPU/timer endpoints; no actual GUI/audio/timing/WCET/media/export claim.'])
 (out/'main-pump.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],rows,flush=True)


if __name__=='__main__':main()
