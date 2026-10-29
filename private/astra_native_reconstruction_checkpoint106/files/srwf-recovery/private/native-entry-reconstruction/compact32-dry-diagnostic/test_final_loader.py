"""Exact final compact32 loader/payload fault matrix; init/BIOS/CRC explicitly stubbed."""
from pathlib import Path
import sys,json,inspect,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'loader'));import test_loader as t
report=json.loads((P/'media-preparation.json').read_text());c=report['contract'];aux=(P/'FCORE.bound.BIN').read_bytes();target=t.TARGET.read_bytes();g=t.l.generate(c)
assert g['exe']==(P/'SRWFMOD.EXE').read_bytes()
def actual_fixture(size,block=True):
 assert size==len(aux) and block
 return target,aux,c,g
t.fixture=actual_fixture
src=inspect.getsource(t.run).replace('aux[4096:4736]',"aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]")
assert src!=inspect.getsource(t.run)
exec(compile(src,'<exact-final-loader-run>','exec'),t.__dict__)
faults=['none','missing_aux','first_short','short_aux','corrupt_aux','second_corrupt','last_corrupt','short_body','bad_header','corrupt_body','two_mib','copy_corruption','last_preimage','bad_index_before','init_failure','init_index_corrupt','init_scalar_corrupt','init_source_corrupt']
rows=[]
for fault in faults:
 rows.append(t.run(len(aux),fault));print(fault,flush=True)
rows.append(t.run(len(aux),irq_initial=0))
r={'status':'PASS_EXACT_FINAL_COMPACT32_LOADER_INSTRUCTION_MODEL','cases':rows,'resident_sha256':hashlib.sha256(aux).hexdigest(),'wrapper_sha256':hashlib.sha256(g['exe']).hexdigest(),'base_test_source_sha256':hashlib.sha256((P.parent/'loader/test_loader.py').read_bytes()).hexdigest(),'scope':['Exact final wrapper and bound149504-byte payload, all copy-loop instructions; no acceleration.','Final20scalar and160index-word publication observed.','BIOS I/O, CRC and native init explicitly stubbed; NOT native game or audio acceptance.','Only substitution from saved run: real fixture and authenticated index source offset.']}
(P/'final-loader-test-report.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
