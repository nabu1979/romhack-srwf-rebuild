"""Controlled original-native allocator capacity test for old release certificates.
No GUI/media/state export. All foreign assignments execute authenticated native
KeyOn/allocator instructions; positive ENVX observations are explicit synthetic.
"""
from pathlib import Path
import importlib.util,sys,json,hashlib
P=Path(__file__).resolve().parent;D=P.parents[1]
spec=importlib.util.spec_from_file_location('parent_stop_repro',P.parent/'reproduce.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
e=p.e;t=e.t
build=D/'failure-01/build-compact9-envx';ofs=e.compile_offsets(build,P)
t.RRVM=e.d.DiagnosisVM;m=t.boot(build,4,ofs);e.attach(m)
for i in range(9):m.tick_number=i+1;m.tick(4)
p.menu_bank0(m);before=p.snapshot(m);old=e.pending(m);assert old==[3]
rows=[]
for i in range(32):
 mask=m.call('f_native_keyon',(4,0,0,36+i%24,127,64),align=4)
 assert mask>0 and not mask&(mask-1)
 v=mask.bit_length()-1
 m.call('rrd_service',align=0)
 rows.append(dict(call=i+1,foreign_voice=v,old_hazard_voice=v in old,rra_errors=m.adapter('errors'),rra_failed=m.adapter('failed',1),rra_unknown=m.adapter('unknown_force',1)))
 if v in old:break
assert rows[-1]['old_hazard_voice'],rows
assert m.adapter('failed',1)==1 and m.adapter('errors')>0 and m.adapter('unknown_force',1)==0
r=dict(status='REPRODUCED_OLD_RELEASE_CERTIFICATE_FAILURE_AFTER_AUTHENTICATED_FOREIGN_REALLOCATION',resident_sha256=m.meta['resident_sha256'],source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),before=before,assignments=rows,after=p.snapshot(m),limits=['Controlled native capacity scenario, not observed actual GUI SE occupancy','Explicit positive ENVX synthetic release tail, actual linked media02 corrected source plus authenticated original native KeyOn/allocator/observer/service instructions','No state snapshot/ROM bytes/disassembly/media/GUI written; reports scalar diagnostic fields only','No proposed relaxation of original srt native write authority'])
(P/'foreign-capacity-results.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
