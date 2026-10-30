"""Fresh actual MAIN-pump candidate boot and changed-path regression run."""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import test_main_pump as h
t=h.t
out=P/'new';out.mkdir(exist_ok=True)
build=P.parent/'build-compact9'
assert hashlib.sha256((build/'FCORE.BIN').read_bytes()).hexdigest()=='8a74a77b0c1809f153412aba5acff0d1a11dfda015b905acef36884ff357d120'
ofs=h.e.compile_offsets(build,out);t.RRVM=h.e.d.DiagnosisVM
base=t.boot(build,4,ofs)
m=base.clone()
for _ in range(8):m.tick(4)
rows=h.causal(m,True)
report=dict(status='PASS_NEW_REGULAR_MAIN_FREE_ONCE_BUSY_AND_STATIONARY',cases=rows,
            resident_sha256=base.meta['resident_sha256'],script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            limits=['Actual new linked core and original MAIN, native Stop/Close/VabClose/Flush paths with synthetic native contexts, SPU and timer. No API retry/helper after initial lifecycle ingress.'])
(out/'main-pump.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'],rows,flush=True)
import regressions
results=regressions.run(base,out)
