"""Actual separately linked quiet-fallback build; new diagnostic outputs only."""
from pathlib import Path
import hashlib
import sys
P=Path(__file__).resolve().parent
D=P.parents[2]
sys.path.insert(0,str(D/'failure-diagnosis'))
sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t
build=P.parent/'build-compact9'
assert hashlib.sha256((build/'FCORE.BIN').read_bytes()).hexdigest()=='71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864'
ofs=e.compile_offsets(build,P)
t.RRVM=e.d.DiagnosisVM
m=t.boot(build,4,ofs)
print('ACTUAL_NEW_QUIET_BUILD_BOOT_PASS',m.meta['resident_sha256'],flush=True)
import quiet_cases
results=quiet_cases.run(m)
