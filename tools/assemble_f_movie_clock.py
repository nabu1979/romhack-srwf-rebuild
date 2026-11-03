#!/usr/bin/env python3
"""Add the verified movie suspension adapter to SAVE_CLOCK01; all disc assets unchanged."""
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
 s=inspect.getsource(loader._scalar_contract);need(s.count('1<=len(out)<=40')==1,'hook limit');exec(compile(s.replace('1<=len(out)<=40','1<=len(out)<=60'),'<save-clock>','exec'),loader.__dict__)
 old=json.loads((a.baseline/'build.json').read_text());core=bytearray((a.baseline/'FCORE.bound.BIN').read_bytes())
 need(sha(core)==old['combined_core_sha256']=='49266733d418cccaabc38756c8caf79724416f569f5ab8e6bf67d4cda78a9fcf','SAVE_CLOCK01 core')
 adapter=json.loads((a.adapter/'build.json').read_text());image=(a.adapter/'adapter.bin').read_bytes();need(sha(image)==adapter['sha256'] and not adapter['observe_only'],'production adapter identity')
 start=adapter['base']-0x80200000;need(start>=max(hi for lo,hi in old['contract']['zero_ranges'])-0x80200000 and start+len(image)<=len(core),'reserved padding bounds');need(not any(core[start:start+len(image)]),'empty adapter reservation');core[start:start+len(image)]=image
 need(adapter['hook']==[0x800f6110,0x0c019917,0x0c1732c0],'specific movie call only')
 patches=[tuple(x) for x in old['contract']['patches'] if x[0]!=0x800671b0]+[tuple(adapter['hook'])]
 exe=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();need(sha(exe)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','original executable')
 c=old['contract'];block=c['index_block'];contract=loader.make_contract(exe,bytes(core),patches,init_entry=c['init_entry'],code_ranges=c['code_ranges']+adapter['code_ranges'],zero_ranges=c['zero_ranges']+adapter['zero_ranges'],index_source=block['source'],index_archive_size=block['new_archive_size'],archive_policy='repacked-stop')
 generated=loader.generate(contract);wrapper=generated['exe'];need(generated['code_data_bytes']<=4096 and len(contract['patches'])==60,'loader capacity')
 changes={}
 with (a.baseline/'SRWF_F_SKIP_DIAGNOSTIC.bin').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
  need(sha(raw)=='4c9b996d04ca04fe3dc8baf11a188c808fc93d1a6aa93c446fe3ded9caa781fb','SAVE_CLOCK01 raw')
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
 report=dict(old);report.update(schema='srwf-movie-clock-media-v1',baseline_raw_sha256=old['image_sha256'],baseline_core_sha256=old['combined_core_sha256'],combined_core_sha256=sha(core),wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],image_sha256=digest.hexdigest(),contract=contract,patch_count=60,changed_sectors=sorted(changes),movie_clock=adapter,limits=['Native STR playback owns CD/MDEC; custom score suspended until return.','Cold-boot movie and return validation required.'])
 (a.out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['combined_core_sha256','image_sha256','wrapper_code_data_bytes']}))
if __name__=='__main__':main()
