"""Fresh actual queue-gate candidate, no media/runtime-source changes."""
from pathlib import Path
import hashlib
import sys
P=Path(__file__).resolve().parent;D=P.parents[2]
sys.path.insert(0,str(D/'main-pump-03/tests'))
import test_main_pump as h
t=h.t
build=P.parent/'build-compact9'
assert hashlib.sha256((build/'FCORE.BIN').read_bytes()).hexdigest()=='09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039'
ofs=h.e.compile_offsets(build,P);t.RRVM=h.e.d.DiagnosisVM
base=t.boot(build,4,ofs)
m=base.clone()
for _ in range(8):m.tick(4)
import queue_cases
results=queue_cases.run(base,m,P)
