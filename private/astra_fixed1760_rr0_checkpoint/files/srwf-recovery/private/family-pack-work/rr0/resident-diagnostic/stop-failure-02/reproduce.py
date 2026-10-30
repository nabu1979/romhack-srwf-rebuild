"""Actual original MAIN BGM command ingress and menu-SE reassignment diagnosis.
Only this NEW directory receives offset constants and scalar/hash reports.
No frozen source/build/media or previous test artifact is modified.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

P = Path(__file__).resolve().parent
D = P.parent
sys.path.insert(0, str(D/'failure-diagnosis'))
import extended as e
t = e.t

C = 0x80145820
QUEUE = 0x80054258
MAIN = 0x80054308


def snapshot(m):
    return dict(lpr=m.lpr(), rrd=m.diag(), state=m.snapshot(),
                forces=m.adapter('forces'), pending=e.diffs(m),
                bgm_state=m.get(C+0x14b, 1), queue_count=m.get(C+0x149, 1),
                native_context_flags=m.get(t.CTX+0x98),
                master=[m.get(C+0x144, 2), m.get(C+0x146, 2)],
                context_volumes=[m.get(t.CTX+0x5c, 2), m.get(t.CTX+0x5e, 2)],
                native_kon=m.get(t.KON), native_koff=m.get(t.KOF),
                hardware_pending_on=m.spu.pending_on)


def ingress_fixture(m):
    # Exact successful original Play handler's state0x81; empty original ring.
    m.put(C+0x10, C+0x18);m.put(C+0x14, C+0x18)
    m.put(C+0x149, 0, 1);m.put(C+0x14a, 0, 1);m.put(C+0x14b, 0x81, 1)
    m.put(C+0x14c, 0, 2);m.put(C+0x14e, 1, 2);m.put(C+0xa, 0, 2)


def menu_bank0(m):
    # Separate native VAB0, its actual lookup slots and foreign owner4 context.
    fc=0x80616000
    m.put(0x80150208, fc);m.put(fc+0x26, 0, 1)
    for off in (0x58,0x5a,0x5c,0x5e,0x60):m.put(fc+off,127,2)
    for ch in range(16):m.put(fc+96+2*ch,127,2)
    m.put(0x801512a8,1,1);m.put(0x80151270,128,2)
    m.put(0x801511e8,t.H);m.put(0x801511a8,t.PROG);m.put(0x80151230,t.TONE)
    m.put(0x80151308,0x20000)


def run():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,default=D/'failure-01/build-compact9-envx')
    args=ap.parse_args();build=args.build.resolve();ofs=e.compile_offsets(build,P)
    t.RRVM=e.d.DiagnosisVM
    m=t.boot(build,4,ofs)
    e.attach(m)
    # Explicit positive release observations keep the first natural non-RR0
    # musical-off hazard live; all note callbacks are ordinary source events.
    for i in range(9):m.tick_number=i+1;m.tick(4)
    assert m.lpr()['source_steps']==75 and not m.lpr()['fault'] and not m.diag()['fault']
    base=m.clone();rows=[]
    q=base.clone();ingress_fixture(q)
    before=snapshot(q)
    # Native type5 = Stop/fade command, target0, factor1 =>127 callback frames.
    assert q.call(QUEUE,(0x05010000,),align=4)==1
    q.call(MAIN,align=4)
    after_command=snapshot(q)
    for i in range(6):q.tick_number=10+i;q.tick(4);q.call(MAIN,align=4)
    after_ticks=snapshot(q)
    rows.append(dict(case='actual_original_type5_queue_dispatch_fade',before=before,
                     after_command=after_command,after_6_callbacks=after_ticks))
    print('TYPE5',json.dumps(rows[-1]),flush=True)

    q=base.clone();q.spu.__class__=e.DynamicSPU;menu_bank0(q)
    old=e.pending(q);assert old==[3],old
    before=snapshot(q)
    mask=q.call('f_native_keyon',(4,0,0,36,127,64),align=4)
    assert mask>0 and not mask&(mask-1)
    voice=mask.bit_length()-1
    after_assign=snapshot(q)
    q.call('rrd_service',align=0)
    after_service=snapshot(q)
    for i in range(5):q.tick_number=10+i;q.tick(4)
    after_ticks=snapshot(q)
    rows.append(dict(case='actual_foreign_menu_SE_keyon_reuses_release_voice',
                     old_hazard_voices=old,foreign_voice=voice,same_physical_voice=voice in old,
                     before=before,after_assignment_before_Flush=after_assign,
                     after_service_before_Flush=after_service,after_5_callbacks=after_ticks))
    print('MENU_SE',json.dumps(rows[-1]),flush=True)
    report=dict(status='DIAGNOSED_ACTUAL_NATIVE_BGM_INGRESS_AND_MENU_SE_REASSIGNMENT',
                resident_sha256=m.meta['resident_sha256'],candidate_identity=m.meta['candidate_identity'],
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                cases=rows,
                limits=['Actual original BGM queue/dispatcher/fade/KeyOn/allocator and corrected media02 linked resident instructions.',
                        'Synthetic bank/context geometry and explicit positive ENVX observations; no actual GUI, audio, DMA, WCET or DuckStation timing claim.',
                        'Original command inputs are controlled test parameters; actual GUI input command bytes were not observed.',
                        'No frozen source/build/media change, state export, repository or upload.'])
    (P/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],flush=True)


if __name__=='__main__':run()
