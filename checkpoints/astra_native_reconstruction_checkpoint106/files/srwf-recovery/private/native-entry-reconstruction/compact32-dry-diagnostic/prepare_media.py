"""Local compact32-dry-diagnostic technical-cue assembly. Requires authenticated original raw media.
No input edits or external writes. All generic production object files equal full65.
"""
from pathlib import Path
import argparse,json,struct,sys,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[3];PRIVATE=P.parents[1]
sys.path.insert(0,str(PRIVATE/'astra-common-converter/all65-package'))
sys.path.insert(0,str(P.parent/'loader'))
import archive,loader_index as loader
import disc_layout_compact as disc
sha=lambda b:hashlib.sha256(b).hexdigest()
SCOPE='Local technical-cue regression only: PS archive14 Koji triggers SS record32 newly named bus4 diagnostic; no formal mapping'
MAPPING={'scope':SCOPE,'entries':[{'ps_archive_entry':14,'ss_record':32}]}
def preparation():
 b=json.loads((P/'build.json').read_text());sy=b['symbols'];core=(P/'FCORE.BIN').read_bytes();assert sha(core)==b['resident_sha256']
 inputs=PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files';target=(inputs/'SLPS_017.27').read_bytes();original=(inputs/'BGM.BIN').read_bytes()
 assert sha(target)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
 cache=PRIVATE/'reconstruction-v5/canonical-candidate-v3/cache/record-32';banks={32:((PRIVATE/'effect-diagnostic/generated-v2/record-32/bus4-dry-control.vh').read_bytes(),(cache/'samples.adpcm').read_bytes())}
 assert b['diagnostic_admission']['record']==32 and b['diagnostic_admission']['explicit_flag'] is True
 assert len(banks[32][0])==12320 and sha(banks[32][0])=='1f71d7f9f464c35ecbf23944ca7a89ff41cdf24b8f83be5d706f11b198160873'
 assert len(banks[32][1])==110112 and sha(banks[32][1])=='bc904d5a3bb7f34228f5d3a44e8dbe381e97c51e9aa76180dae4b7f5afc6331d'
 packed,ar=archive.repack(original,mapping={14:32},banks=banks,scope=SCOPE,alignment=4)
 patches=[];sites=[];word=lambda a:struct.unpack_from('<I',target,a-0x80010000+2048)[0]
 native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
 calls=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(x,'volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'close')for x in [0x8005419c,0x800545d8,0x80054de0]]
 for a,n in calls:
  pre=0x0c000000|((native[n]>>2)&0x3ffffff);assert word(a)==pre,(hex(a),hex(word(a)),hex(pre))
  dest='srwf_psf_'+n;patches.append((a,pre,0x0c000000|((sy[dest]>>2)&0x3ffffff)));sites.append({'address':a,'target':dest,'original_target':native[n]})
 for a,n,pre0,pre1 in [(0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)]:
  assert (word(a),word(a+4))==(pre0,pre1),(hex(a),hex(word(a)),hex(word(a+4)))
  patches.extend([(a,pre0,0x08000000|((sy[n]>>2)&0x3ffffff)),(a+4,pre1,0)]);sites.append({'address':a,'target':n})
 assert len(patches)==19
 boot={'patches':patches,'init_entry':sy['srwf_psf_init'],'code_ranges':b['code_ranges'],'zero_ranges':b['zero_ranges'],'index_source':sy['measured_index_table_reservation']}
 off=boot['index_source']-0x80200000;assert core[off:off+640]==bytes(640)
 bound=core[:off]+packed[:640]+core[off+640:]
 c=loader.make_contract(target,bound,patches,init_entry=boot['init_entry'],code_ranges=boot['code_ranges'],zero_ranges=boot['zero_ranges'],index_source=boot['index_source'],index_archive_size=len(packed),archive_policy='repacked-stop')
 g=loader.generate(c)
 assert len(c['patches'])==20 # 19 native scalars + loader-owned SetMem8; complete640-byte index separate.
 layout=archive.plan_independent_extent(new_archive_bytes=len(packed),resident_bytes=len(core),bgm_start_lba=1330,old_bgm_bytes=len(original),other_file_spans=[],track2_index00=214414)
 (P/'BGM.BIN').write_bytes(packed);(P/'FCORE.bound.BIN').write_bytes(bound);(P/'SRWFMOD.EXE').write_bytes(g['exe'])
 report={'status':'PREPARED_NOT_BOOTED','diagnostic_policy_binding':{'policy':'live_bus4_dry_control_diagnostic_v1','vh_sha256':sha(banks[32][0]),'vb_sha256':sha(banks[32][1]),'core_sha256':sha(core),'not_recovered_old_v5_policy':True,'canonical_admission_unchanged':'51/14'},'mapping':MAPPING,'archive':ar,'layout':layout,'boot_spec':boot,'contract':c,'hook_sites':sites,'resident_template_sha256':sha(core),'resident_bound_sha256':sha(bound),'wrapper_sha256':sha(g['exe']),'wrapper_bytes':len(g['exe']),'wrapper_code_data_bytes':g['code_data_bytes'],'index_bytes':640,'native_scalar_patches':19,'loader_owned_scalar_patches':1,'generic_objects_all31_byte_identical_to_full65':all(x[2]for x in json.loads((P/'generic-objects-proof.json').read_text())),'limits':['No formal mapping','Only record32 descriptor included; not full65-media proof','No boot/audio/physicalIRQ acceptance','Repacked archive failure policy is diagnostic-stop; never claims original fallback']}
 (P/'media-preparation.json').write_text(json.dumps(report,indent=2)+'\n')
 return core,banks,boot,report

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path);ap.add_argument('--cue',type=Path);args=ap.parse_args();core,banks,boot,report=preparation()
 if args.raw:
  assert args.cue,'Explicit cue required';original=args.raw.read_bytes();cue=args.cue.read_bytes()
  patches,r=disc.plan(original,cue,mapping_document=MAPPING,banks=banks,core_template=core,boot_spec=boot)
  check=disc.validate(original,cue,patches,mapping_document=MAPPING,banks=banks,core_template=core,boot_spec=boot);assert r==check
  out=P/'SRWF_compact32-dry-diagnostic_technical.bin'
  with out.open('xb')as f:
   for lba in range(len(original)//2352):f.write(patches.get(lba,original[lba*2352:(lba+1)*2352]))
  h=hashlib.sha256()
  with out.open('rb')as f:
   for lba in range(len(original)//2352):
    actual=f.read(2352);assert actual==patches.get(lba,original[lba*2352:(lba+1)*2352]);h.update(actual)
   assert not f.read(1)
  out.with_suffix('.cue').write_text('FILE "'+out.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
  r.update(output_sha256=h.hexdigest(),output_bytes=out.stat().st_size,generated_media_saved=True,saved_bytes_independently_reread=True)
  (P/'media-validation.json').write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items()if k not in('archive','contract','boot_spec','hook_sites')},indent=2))
if __name__=='__main__':main()
