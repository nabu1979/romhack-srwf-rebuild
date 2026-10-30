"""ONE separately authorized quietfallback private RR0 diagnostic image; preserve failedmedia01/02. No GUI/export/install or original mutations.
Default prepares/verifies components only. --emit additionally requires the exact
loader fault-matrix pass and creates the sole raw BIN/CUE with exclusive writes.
"""
from pathlib import Path
import argparse,hashlib,json,struct,sys
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic');ROOT=P.parents[4];PRIVATE=ROOT/'srwf-recovery/private';BUILD=P/'stop-failure-02/quiet-fix/build-compact9';OUT=P/'media-03'
sys.path[:0]=[str(PRIVATE/'native-entry-reconstruction/loader'),str(PRIVATE/'native-entry-reconstruction/compact31'),str(PRIVATE/'astra-common-converter/all65-package')]
import archive,loader_index as loader,disc_layout_compact as disc
sha=lambda b:hashlib.sha256(b).hexdigest()
RAW=PRIVATE/'media-recovered/disc.bin';CUE=PRIVATE/'media-recovered/disc.cue'
SCOPE='ONE private RR0 owned-natural diagnostic: original SoundTestNo16->logical7->PSarchive7 replaced by SSrecord9; all other originalPS payloads retained; no formal song mapping'
MAPPING={'scope':SCOPE,'entries':[{'ps_archive_entry':7,'ss_record':9}]}

def save_exact(path,data):
 if path.exists():assert path.read_bytes()==data,('existing component drift',path)
 else:path.write_bytes(data)
def hash_file(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def prepare():
 OUT.mkdir(exist_ok=True)
 meta=json.loads((BUILD/'build.json').read_text());plan=json.loads((BUILD/'hook-plan.json').read_text())
 assert meta['resident_sha256']==plan['resident_sha256']=='71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864'
 for rel,h in meta['source_sha256'].items():assert hash_file(ROOT/rel)==h,rel
 core=(BUILD/'FCORE.BIN').read_bytes();assert sha(core)==meta['resident_sha256']
 target=(PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();assert sha(target)==loader.ORIGINAL_SHA
 val=lambda a,n:target[2048+a-0x80010000:2048+a-0x80010000+n]
 logical=val(0x8012ca74+2*15,1)[0];entry=val(0x80127164+logical,1)[0];assert(logical,entry)==(7,7)
 oldlogical=val(0x8012ca74+2*19,1)[0];oldentry=val(0x80127164+oldlogical,1)[0];assert(oldlogical,oldentry)==(16,16)
 G=P/'converter/generated';vh=(G/'staged.vh').read_bytes();vb=(G/'samples.adpcm').read_bytes();cert=json.loads((G/'owned-natural-certificate.json').read_text());assert sha(vh)==cert['staged_vh_sha256']and sha(vb)==cert['sample_adpcm_sha256']
 original_archive=(PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/BGM.BIN').read_bytes();packed,ar=archive.repack(original_archive,mapping={7:9},banks={9:(vh,vb)},scope=SCOPE,alignment=4)
 index=plan['index_source'];off=index-0x80200000;assert core[off:off+640]==bytes(640);bound=core[:off]+packed[:640]+core[off+640:]
 patches=[(r['address'],r['preimage'],r['replacement'])for r in plan['scalar_patches']];assert len(patches)==33
 boot={'patches':patches,'init_entry':plan['init_entry'],'code_ranges':plan['code_ranges'],'zero_ranges':plan['zero_ranges'],'index_source':index}
 c=loader.make_contract(target,bound,patches,init_entry=boot['init_entry'],code_ranges=boot['code_ranges'],zero_ranges=boot['zero_ranges'],index_source=index,index_archive_size=len(packed),archive_policy='repacked-stop');g=loader.generate(c)
 assert len(c['patches'])==34 and len(g['exe'])==38912 and g['code_data_bytes']<=4096
 wrapper_sectors=disc.sectors(len(g['exe']));lo,hi=disc.PROFILE['wrapper_owned_blank'];corelo=lo+wrapper_sectors;corehi=corelo+disc.sectors(len(bound));assert(corelo,corehi)==(214283,214397)and corehi<=hi
 def tail_extent(*,new_archive_bytes,resident_bytes,bgm_start_lba,old_bgm_bytes,other_file_spans,track2_index00):
  assert(new_archive_bytes,resident_bytes,bgm_start_lba,old_bgm_bytes,track2_index00)==(len(packed),len(bound),1330,len(original_archive),214414)
  end=bgm_start_lba+disc.sectors(new_archive_bytes);oldend=bgm_start_lba+disc.sectors(old_bgm_bytes);assert end<=oldend
  for x,y in other_file_spans:
   assert corehi<=x or y<=lo,('tail/file owner collision',x,y)
  return dict(bgm_extent=[bgm_start_lba,end],bgm_directory_bytes=new_archive_bytes,fcore_extent=[corelo,corehi],fcore_directory_bytes=resident_bytes,original_bgm_extent=[bgm_start_lba,oldend],remaining_tail_sectors=oldend-end,wrapper_extent=[lo,corelo],verified_blank_span=[lo,hi],preserved_blank_after_core=[corehi,hi],other_file_lbas_unchanged=True,track2_lba_unchanged=True,requires_explicit_directory_rewrite=True,media_emitted=False,scope='FCORE and wrapper share ONLY the inherited authenticated blank span; no arbitrary free-sector scan')
 # Change only the explicit owned-extent planner in this private process. Every
 # original hash, XA, CDDA, ISO, file/index/preimage check remains enforced.
 archive.plan_independent_extent=tail_extent
 raw=RAW.read_bytes();cue=CUE.read_bytes();assert sha(raw)==disc.PROFILE['sha256']
 sectormap,report=disc.plan(raw,cue,mapping_document=MAPPING,banks={9:(vh,vb)},core_template=core,boot_spec=boot)
 checked=disc.validate(raw,cue,sectormap,mapping_document=MAPPING,banks={9:(vh,vb)},core_template=core,boot_spec=boot);assert checked==report
 assert report['files']['FCORE.BIN;1']['sha256']==sha(bound)and report['files']['SRWFMOD.EXE;1']['sha256']==sha(g['exe'])
 assert report['unselected_archive_payloads_byte_identical']and report['original_executable_byte_identical']and report['cdda_and_final_gap_byte_identical']
 expected=hashlib.sha256()
 for lba in range(len(raw)//2352):expected.update(sectormap.get(lba,raw[lba*2352:(lba+1)*2352]))
 name='SRWF_RR0_record9_SoundTestNo16_quietfix_private.bin';newcue=cue.decode('ascii').replace('disc.bin',name).encode('ascii');geom=disc.cue_geometry(newcue);assert(geom['file'],geom['index00'],geom['index01'])==(name,214414,214564)
 save_exact(OUT/'BGM.BIN',packed);save_exact(OUT/'FCORE.bound.BIN',bound);save_exact(OUT/'SRWFMOD.EXE',g['exe'])
 r=dict(status='PREPARED_SECTOR_VERIFIED_NOT_EMITTED',mapping=MAPPING,displayed_route={'soundtest_no':16,'cursor':15,'logical':logical,'archive':entry,'source_record':9,'old_family_No20_archive16_not_used':True},source_raw_sha256=sha(raw),source_cue_sha256=sha(cue),expected_image_sha256=expected.hexdigest(),raw_bytes=len(raw),image_name=name,cue_name=name[:-4]+'.cue',resident_template_sha256=sha(core),resident_bound_sha256=sha(bound),wrapper_sha256=sha(g['exe']),wrapper_bytes=len(g['exe']),wrapper_code_data_bytes=g['code_data_bytes'],native_scalar_patches=33,total_scalar_patches=34,index_words=160,archive=ar,sector_report=report,boot_spec=boot,contract=c,bank={'record':9,'vb_bytes':len(vb),'vh_bytes':len(vh),'sample_adpcm_sha256':sha(vb),'staged_vh_sha256':sha(vh),'capability':cert['capability']},component_source_hashes={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in [Path(__file__),Path(disc.__file__),Path(loader.__file__),Path(archive.__file__)]},limits=['Only local private preparation; one explicit SS9 technical replacement, no formal music mapping','No original raw/executable/audio/input edits','Loader/native actual normal boot/audio/setting/counter approval remains separate','No export/upload/GUI/production adoption'])
 save_exact(OUT/'preparation.json',(json.dumps(r,indent=2)+'\n').encode())
 return raw,cue,sectormap,newcue,r

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--emit',action='store_true');a=ap.parse_args();raw,cue,patches,newcue,r=prepare()
 if not a.emit:print(json.dumps({k:r[k]for k in ['status','displayed_route','expected_image_sha256','resident_template_sha256','resident_bound_sha256','wrapper_bytes','wrapper_code_data_bytes','bank']},indent=2));return
 test=json.loads((OUT/'loader-tests.json').read_text());assert test['status']=='PASS_EXACT_RR0_DIAGNOSTIC_LOADER_INSTRUCTION_MODEL'and test['resident_bound_sha256']==r['resident_bound_sha256']and test['wrapper_sha256']==r['wrapper_sha256']and len(test['cases'])==19
 image=OUT/r['image_name'];cp=OUT/r['cue_name'];assert not image.exists()and not cp.exists(),'ONE image emission only; do not overwrite/retry uncertain output'
 with image.open('xb')as f:
  for lba in range(len(raw)//2352):f.write(patches.get(lba,raw[lba*2352:(lba+1)*2352]))
 with cp.open('xb')as f:f.write(newcue)
 assert image.stat().st_size==r['raw_bytes']and hash_file(image)==r['expected_image_sha256']
 # Complete raw readback: every byte outside the explicit sector map is original;
 # changed-sector XA equations were independently reconstructed before emission.
 with image.open('rb')as f:
  for lba in range(len(raw)//2352):assert f.read(2352)==patches.get(lba,raw[lba*2352:(lba+1)*2352]),lba
 assert hash_file(RAW)==r['source_raw_sha256']and CUE.read_bytes()==cue
 r.update(status='EMITTED_ONE_PRIVATE_VERIFIED_NOT_BOOTED',image_path=str(image),cue_path=str(cp),media_sha256=hash_file(image),cue_sha256=hash_file(cp),all_emitted_sectors_readback_equal=True,original_inputs_unchanged=True,loader_fault_cases=19,normal_boot_tested=False)
 (OUT/'emission.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r[k]for k in ['status','image_path','cue_path','media_sha256','cue_sha256','displayed_route','bank','total_scalar_patches']},indent=2))
if __name__=='__main__':main()
