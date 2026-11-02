#!/usr/bin/env python3
"""Add the verified save-boundary adapter to SLIM01; all disc assets unchanged."""
import argparse,hashlib,inspect,json,mmap,sys
from pathlib import Path

def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,why):
 if not ok:raise ValueError(why)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('workspace','baseline','adapter','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();need(__debug__,'normal Python required');need('private' in a.out.parts and not a.out.exists(),'fresh private output')
 private=a.workspace/'srwf-recovery/private';sys.path[:0]=[str(private/'native-entry-reconstruction/loader'),str(private/'native-entry-reconstruction/compact31')]
 import loader_index as loader
 import disc_layout_compact as disc
 need(sha(Path(loader.__file__).read_bytes())=='0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f','loader identity')
 s=inspect.getsource(loader._scalar_contract);need(s.count('1<=len(out)<=40')==1,'hook limit');exec(compile(s.replace('1<=len(out)<=40','1<=len(out)<=59'),'<save-clock>','exec'),loader.__dict__)
 old=json.loads((a.baseline/'build.json').read_text());core=bytearray((a.baseline/'FCORE.bound.BIN').read_bytes())
 need(sha(core)==old['combined_core_sha256']=='14c3d301597c7e71e57f935e3c53c1770085ca2596ea5f841802cd7f44288509','SLIM01 core')
 adapter=json.loads((a.adapter/'build.json').read_text());image=(a.adapter/'adapter.bin').read_bytes();need(sha(image)==adapter['sha256'],'adapter identity')
 start=adapter['base']-0x80200000;need(start>=max(hi for lo,hi in old['contract']['zero_ranges'])-0x80200000 and start+len(image)<=len(core),'reserved padding bounds');need(not any(core[start:start+len(image)]),'empty adapter reservation');core[start:start+len(image)]=image
 need(adapter['hook']==[0x8012802c,0x8006a880,0x805cc840],'specific save handler only')
 patches=[tuple(x) for x in old['contract']['patches'] if x[0]!=0x800671b0]+[tuple(adapter['hook'])]
 exe=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();need(sha(exe)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','original executable')
 c=old['contract'];block=c['index_block'];contract=loader.make_contract(exe,bytes(core),patches,init_entry=c['init_entry'],code_ranges=c['code_ranges']+adapter['code_ranges'],zero_ranges=c['zero_ranges']+adapter['zero_ranges'],index_source=block['source'],index_archive_size=block['new_archive_size'],archive_policy='repacked-stop')
 generated=loader.generate(contract);wrapper=generated['exe'];need(generated['code_data_bytes']<=4096 and len(contract['patches'])==59,'loader capacity')
 changes={}
 with (a.baseline/'SRWF_F_SKIP_DIAGNOSTIC.bin').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
  need(sha(raw)=='6571563d8c558bdb673032fa503262dcb13767a007316fb73acd27e76b1d940d','SLIM01 raw')
  root=disc.xa.validate_sector(raw[22*2352:23*2352],22);rows,_=disc.records(root);by={n:r for _,r,n in rows}
  for name,payload in ((disc.CORE,core),(disc.WRAPPER,wrapper)):
   record=by[name];lba,size=disc.both(record,2),disc.both(record,10);need(size==len(payload),'unchanged ISO extent')
   for i in range(disc.sectors(size)):
    at=lba+i;sector=disc._expected_sector(raw,at,payload[i*2048:(i+1)*2048].ljust(2048,b'\0'),i==disc.sectors(size)-1)
    if sector!=raw[at*2352:(at+1)*2352]:changes[at]=sector
  for at,sector in changes.items():disc.xa.validate_sector(sector,at)
  a.out.mkdir(parents=True);path=a.out/'SRWF_F_SKIP_DIAGNOSTIC.bin';digest=hashlib.sha256()
  with path.open('xb') as dest:
   for at in range(len(raw)//2352):
    sector=changes.get(at,raw[at*2352:(at+1)*2352]);dest.write(sector);digest.update(sector)
  with path.open('rb') as check:
   for at in range(len(raw)//2352):need(check.read(2352)==changes.get(at,raw[at*2352:(at+1)*2352]),'full readback')
   need(not check.read(1),'no trailing data')
 (a.out/'SRWF_F_SKIP_DIAGNOSTIC.cue').write_bytes((a.baseline/'SRWF_F_SKIP_DIAGNOSTIC.cue').read_bytes());(a.out/'FCORE.bound.BIN').write_bytes(core);(a.out/'SRWFMOD.EXE').write_bytes(wrapper)
 report=dict(old);report.update(schema='srwf-save-clock-media-v1',baseline_raw_sha256=old['image_sha256'],baseline_core_sha256=old['combined_core_sha256'],combined_core_sha256=sha(core),wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],image_sha256=digest.hexdigest(),contract=contract,patch_count=59,changed_sectors=sorted(changes),save_clock=adapter,limits=['Save-time music pause retained; queued score catch-up discarded at save return.','Cold-boot save and reload validation required.'])
 (a.out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['combined_core_sha256','image_sha256','wrapper_code_data_bytes']}))
if __name__=='__main__':main()
