from pathlib import Path
import sys,json,struct,hashlib
from trace_codegen import checked_generate,BASE,META
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'));from psf_resident_loader import make_contract,generate
src=ROOT/'srwf-recovery/private/rebuild-baseline/v007';out=ROOT/'srwf-recovery/private/runtime-trace-new';out.mkdir(exist_ok=True)
target=(ROOT/'srwf-recovery/private/v006/files/SLPS_017.27').read_bytes();image=(src/'FCORE.BIN').read_bytes();build=json.loads((src/'build.json').read_text());ext,a=checked_generate(target,image,build);full=image+ext;assert full[:len(image)]==image
c=build['contract'];patches=[list(p)for p in c['patches']if p[0]!=0x800671b0];j=lambda dest:0x08000000|((dest>>2)&0x3ffffff)
for p in patches:
 if p[0]==0x800fabb0:p[2]=j(a.labels['tail_entry'])
word=lambda addr:struct.unpack_from('<I',target,addr-0x80010000+2048)[0]
patches +=[(0x800fa9ac,word(0x800fa9ac),j(a.labels['busy_entry'])),(0x800fa9b0,word(0x800fa9b0),0)]
nc=make_contract(target,full,patches,init_entry=c['init_entry'],code_ranges=c['code_ranges']+[(BASE,BASE+len(a.rows)*4)],zero_ranges=c['zero_ranges']+[(META,BASE+4096)])
g=generate(nc);(out/'FCORE.BIN').write_bytes(full);(out/'SRWFMOD.EXE').write_bytes(g['exe']);(out/'build.json').write_text(json.dumps(dict(contract=nc,symbols=build['symbols'],trace_labels=a.labels,limits='trace-only; no IRQ/audio/MMIO changes; local coldboot candidate not runtime verified'),indent=2));print('candidate',len(full),len(g['exe']),a.labels)
