"""Read-only/synthetic diagnosis of actual v2 native-init terminal, no candidate edit."""
from pathlib import Path
import contextlib, hashlib, json, struct
from scout_fixture import ScoutFixture, INIT, CALLBACK, SOFTMASK, VM
from build_scout import inputs

P=Path(__file__).resolve().parent

def main():
    original,core,meta,blob,a,hooks,m=inputs();h=hooks['native_init_guard']
    cases=[]
    with (P/'native-init-diagnosis.log').open('w')as log,contextlib.redirect_stdout(log):
        # Actual current generated entry guard, authentic native wrapper/body.
        q=ScoutFixture();assert q.acquire();q.trace.clear();q.native_calls.clear()
        before=q.field('services');q.call(0x80102b2c,align=0)
        assert q.field('fault')==10 and q.field('guard_bits')==128
        assert q.field('cleaned')==1 and q.get(INIT,2)==1
        assert q.get(CALLBACK)==0 and q.field('services')==before
        cases.append(dict(kind='current_guard_redundant_init',init_before=1,init_after=q.get(INIT,2),
            result='TERMINAL_NATIVE_GUARD_CLEANED',native_result=q.r[2]))

        # In this disposable synthetic VM ONLY, restore the original two entry
        # instructions, to establish original behavior. No disk/game hook changes.
        q=ScoutFixture();assert q.acquire()
        for i,w in enumerate(h['words']):q.code[h['pc']+4*i]=w;VM.put(q,h['pc']+4*i,w)
        old=(q.get(CALLBACK),q.get(SOFTMASK,2),q.imask,q.istat,q.mode,q.target,q.field('active'))
        q.trace.clear();q.native_calls.clear();q.call(0x80102b2c,align=0)
        new=(q.get(CALLBACK),q.get(SOFTMASK,2),q.imask,q.istat,q.mode,q.target,q.field('active'))
        assert old==new and not q.hardware_events() and not q.native_calls and q.r[2]==0
        cases.append(dict(kind='original_nonzero_init_branch',init=1,
            result='NO_HARDWARE_OR_CALLBACK_CHANGE',native_result=0))

        # Stop before any native initialization effects. The actual original
        # branch goes to its mutation path exactly when INIT is zero.
        for initial in(0,1,2,0x100):
            q=ScoutFixture()
            for i,w in enumerate(h['words']):q.code[h['pc']+4*i]=w;VM.put(q,h['pc']+4*i,w)
            q.put(INIT,initial,2);q.pc=h['pc'];q.next_pc=q.pc+4;q.r[29]=0x807ff000
            q.trace.clear()
            for _ in range(30):
                if q.pc in(0x80102ce4,0x80102d88):break
                q.step()
            else:raise AssertionError('native branch not reached')
            assert q.pc==(0x80102ce4 if initial==0 else 0x80102d88)
            assert not q.hardware_events()
            cases.append(dict(kind='original_branch_only',init=initial,continuation=q.pc))
    callers=[]
    for off in range(2048,len(original),4):
        pc=0x80010000+off-2048;w=struct.unpack_from('<I',original,off)[0]
        if w>>26 in(2,3)and (((pc+4)&0xf0000000)|((w&0x3ffffff)<<2))==0x80102b2c:callers.append(pc)
    report=dict(status='PASS_SYNTHETIC_NATIVE_INIT_NOOP_DIAGNOSIS',cases=cases,
        original_sha256=m['original_sha256'],reviewed_scout_sha256=m['scout_sha256'],
        wrapper=0x80102b2c,guard=0x80102cc0,init_halfword=INIT,
        nonzero_branch=0x80102cdc,no_op_return=0x80102d88,mutation_path=0x80102ce4,
        static_direct_wrapper_callers=callers,actual_runtime_caller_captured=False,
        finding='Successful v2 cleanup authenticates INIT=1; original init would take its no-op branch. The unconditional entry guard is over-conservative for this observed call.',
        limits=['No v2 code or media modified; original entry restoration exists only inside a synthetic VM.',
                'Runtime first stop was native-init guard, but dynamic caller PC was not instrumented.',
                'No implication that timer2 is globally spare, that later guards are unnecessary, or that fast pitch is feasible.',
                'Any future narrower guard requires fresh code review, both-branch/provenance/ABI tests and separately authorized cold boot.'])
    (P/'native-init-diagnosis.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
