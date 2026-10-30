"""Exact09a9 two-bind native switch invariant diagnosis; new outputs only."""
from pathlib import Path
import hashlib
import sys
P=Path(__file__).resolve().parent;D=P.parent
sys.path.insert(0,str(D/'failure-diagnosis'));sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t
build=D/'main-pump-03/queue-gate/build-compact9'
assert hashlib.sha256((build/'FCORE.BIN').read_bytes()).hexdigest()=='09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039'
ofs=e.compile_offsets(build,P);t.RRVM=e.d.DiagnosisVM
m=t.boot(build,4,ofs)
for _ in range(8):m.tick(4)
q=m.clone();r.ingress_fixture(q)
q.call('srwf_psf_stop',(0,),align=4)
for _ in range(5):q.advance(16000);q.tick(4);q.call(r.MAIN,align=4)
assert not q.diag()['bound'] and not q.adapter('pinned',1) and q.get(0x801512a9,1)==1
q.call('srwf_psf_play',(0,1,1),align=4,limit=50000000)
assert q.diag()['generation']==q.diag()['session']==2 and q.lpr()['bound']==1
print('ACTUAL_SECOND_BIND_GEN2_PASS',q.diag(),flush=True)
import exercise
result=exercise.run(q)
