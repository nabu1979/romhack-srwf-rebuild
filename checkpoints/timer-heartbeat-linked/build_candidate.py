"""Build isolated own-code payload/loader only; does not make or run disc media."""
import hashlib,json,struct
from pathlib import Path
from link_codegen import *
from psf_resident_loader import make_contract,generate as loader
p=Path(__file__).parent;source=ROOT/'srwf-recovery/private/rebuild-baseline/v007'
original=(ROOT/'srwf-recovery/private/v006/files/SLPS_017.27').read_bytes()
assert hashlib.sha256(original).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
resident=(source/'FCORE.BIN').read_bytes()
assert len(resident)==45056 and hashlib.sha256(resident).hexdigest()=='0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1'
old=json.loads((source/'build.json').read_text());c=old['contract']
word=lambda pc:struct.unpack_from('<I',original,pc-0x80010000+2048)[0]
sites={'alternate_guard':0x800FA7E8,'sound_stop_guard':0x800F7698,'reset_all_guard':0x8006A234,'shutdown_guard':0x800674B8,'registrar_guard':0x80102F68,'config_guard':0x8010F73C,'reset_guard':0x8010F874}
hooks={name:dict(pc=pc,words=(word(pc),word(pc+4)))for name,pc in sites.items()}
assert word(0x80053FE4)==0x0c03ea2e and word(0x80053FE8)==0
ext,a=generate(hooks);full=resident+ext.ljust(END-BASE,b'\0')
assert full[:45056]==resident and len(full)==53248 and BASE+len(ext)<STATE
patches=[list(q)for q in c['patches']if q[0]!=0x800671b0]
new=[[0x80053FE4,word(0x80053FE4),0x0c000000|((a.labels['start_wrapper']>>2)&0x3ffffff)]]
for name,h in hooks.items():
 pc=h['pc'];new.extend([[pc,word(pc),0x08000000|((a.labels[name]>>2)&0x3ffffff)],[pc+4,word(pc+4),0]])
assert not({q[0]for q in patches}&{q[0]for q in new})
nc=make_contract(original,full,patches+new,init_entry=c['init_entry'],code_ranges=c['code_ranges']+[(BASE,BASE+len(ext))],zero_ranges=c['zero_ranges']+[(STATE,END)])
g=loader(nc)
assert len(nc['patches'])==len(c['patches'])+15
assert {tuple(q)for q in c['patches']} <= {tuple(q)for q in nc['patches']}
# Prepare separate private own-code candidate only after every validation above.
out=p/'candidate';out.mkdir(exist_ok=True)
(out/'FCORE.BIN').write_bytes(full);(out/'SRWFMOD.EXE').write_bytes(g['exe'])
(out/'build.json').write_text(json.dumps({'contract':nc,'symbols':old['symbols'],'heartbeat_labels':a.labels,'scope':'isolated one-shot heartbeat; unexecuted; no SPU scheduling changes'},indent=2)+'\n')
report={'accepted_prefix_sha256':hashlib.sha256(resident).hexdigest(),'candidate_resident_sha256':hashlib.sha256(full).hexdigest(),'candidate_loader_sha256':hashlib.sha256(g['exe']).hexdigest(),'append_bytes':len(full)-len(resident),'code_bytes':len(ext),'code_end':hex(BASE+len(ext)),'state_start':hex(STATE),'resident_end':hex(END),'patch_count':len(nc['patches']),'wrapper_code_data_bytes':g['code_data_bytes'],'accepted_patches_retained':True,'runtime_executed':False}
(p/'candidate-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
