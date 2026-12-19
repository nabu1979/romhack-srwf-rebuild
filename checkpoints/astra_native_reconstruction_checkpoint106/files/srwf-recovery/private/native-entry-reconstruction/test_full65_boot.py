"""Full65 final-linked init without the focused fixture's 200M instruction cap.
No acceleration, code mutation, native input modification or hardware claim.
"""
from pathlib import Path
import json,hashlib
from test_linked import VM
P=Path(__file__).resolve().parent
loaded_model_sha256=hashlib.sha256((P/'test_linked.py').read_bytes()).hexdigest()
m=VM(P/'build-01')
assert hashlib.sha256((P/'build-01/FCORE.BIN').read_bytes()).hexdigest()==m.meta['resident_sha256']
assert m.call('srwf_psf_init',limit=2_000_000_000)==1
r={'status':'PASS_FULL65_ACTUAL_LINKED_INIT_IN_SYNTHETIC_VM','calls':m.calls,'resident_sha256':m.meta['resident_sha256'],'elf_sha256':m.meta['elf_sha256'],'instruction_bound':2_000_000_000,'load_hazards':len(m.load_hazards),'loaded_test_model_sha256':loaded_model_sha256,'limitations':['All init instructions executed with no acceleration; same saved synthetic MIPS-I model.','Synthetic modeled RAM, not emulator/hardware/physicalIRQ/boot-time evidence.','Initialization only; no full65 native lifecycle/audio acceptance.']}
(P/'build-01/full65-native-instruction-boot.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['status'],flush=True)
