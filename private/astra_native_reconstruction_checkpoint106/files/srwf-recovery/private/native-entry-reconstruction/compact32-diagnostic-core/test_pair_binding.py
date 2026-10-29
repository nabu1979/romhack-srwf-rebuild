"""Private pair verification. No music/media export. New diagnostic, not old-v5 recovery."""
from pathlib import Path
import hashlib,json,sys,re
P=Path(__file__).resolve().parent;N=P.parent;PRIVATE=N.parent
sys.path.insert(0,str(PRIVATE/'astra-common-converter/all65-package'))
sys.path.insert(0,str(PRIVATE.parents[1]/'srwf-code-recovery/tools'))
import archive,xa_sector
sha=lambda b:hashlib.sha256(b).hexdigest()
def table(path):
 s=path.read_text();m=re.search(r'catalog_vab_admitted\[65\]=\{([^}]+)\}',s);return list(map(int,m[1].split(',')))
def main():
 assert not sys.flags.optimize
 e=N/'compact32-eon-diagnostic';d=N/'compact32-dry-diagnostic'
 same=['FCORE.BIN','FCORE.bound.BIN','SRWFMOD.EXE','resident.elf','assets.c','streams.S','profile-32.c']
 for f in same:assert (e/f).read_bytes()==(d/f).read_bytes(),f
 canonical=table(N/'build-01/assets.c');diagnostic=table(P/'assets.c')
 assert sum(canonical)==51 and canonical[10]==canonical[32]==0
 assert [i for i,(a,b)in enumerate(zip(canonical,diagnostic))if a!=b]==[32] and diagnostic[32]==1
 rows=[]
 for name,_,_ in json.loads((P/'generic-objects-proof.json').read_text()):
  b=(P/name).read_bytes();assert b==(N/'build-01'/name).read_bytes();rows.append([name,sha(b)])
 assert len(rows)==31
 eb=(e/'BGM.BIN').read_bytes();db=(d/'BGM.BIN').read_bytes();assert len(eb)==len(db)
 diffs=[i for i,(a,b)in enumerate(zip(eb,db))if a!=b];er=archive.inspect(eb);dr=archive.inspect(db)
 expected=er[14]['start']+36+4641
 assert diffs==[expected] and eb[expected]==4 and db[expected]==0
 orig=(PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/BGM.BIN').read_bytes();old=archive.inspect(orig,archive.ORIGINAL_SHA)
 for i in range(80):
  if i!=14:assert orig[old[i]['start']:old[i]['end']]==eb[er[i]['start']:er[i]['end']]==db[dr[i]['start']:dr[i]['end']]
 changed=[];rawdiffs=[]
 with next(e.glob('*technical.bin')).open('rb') as ef,next(d.glob('*technical.bin')).open('rb') as df:
  lba=0
  while True:
   a=ef.read(2352);b=df.read(2352);assert len(a)==len(b)
   if not a:break
   if a!=b:
    changed.append(lba);pa=xa_sector.validate_sector(a,lba);pb=xa_sector.validate_sector(b,lba)
    rawdiffs.extend([lba*2352+i for i,(x,y)in enumerate(zip(a,b))if x!=y])
    assert [i for i,(x,y)in enumerate(zip(pa,pb))if x!=y]==[expected%2048]
   lba+=1
 assert lba==228064 and changed==[1330+expected//2048]
 prep=json.loads((e/'media-preparation.json').read_text())
 r={'status':'PASS_DIAGNOSTIC_PAIR_BOUND','new_diagnostic_not_recovered_old_v5':True,'canonical_admission':'51/14 unchanged','diagnostic_admission_data_only_delta':[32],'generic_objects_identical_to_full65':rows,'core_descriptor_loader_exactly_identical_between_policies':same,'archive_pair_only_changed_byte':{'archive_offset':expected,'vh_offset':4641,'eon':4,'dry':0},'pair_media_only_changed_sector':changed,'pair_media_changed_bytes_including_edc_ecc':len(rawdiffs),'full_pair_raw_sectors_compared':lba,'all_other79_original_archive_payloads_equal':True,'remaining_owned_extent_sectors':prep['layout']['remaining_tail_sectors'],'limitations':['No emulator, hardware, IRQ, audio or equivalence claim','Both policies lose independent bus4 DSP/IMXL and use existing native global effect unchanged','Technical PS14 to SS32 only, not a formal song correspondence','No canonical candidate, full65 sources or frozen checkpoint modified']}
 (P/'pair-binding-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
