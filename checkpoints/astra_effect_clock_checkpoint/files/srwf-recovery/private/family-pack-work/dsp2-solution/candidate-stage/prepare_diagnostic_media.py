"""Build only private, explicit PS14->SS10 diagnostic media; never overwrite originals."""
if not __debug__:raise RuntimeError('Upstream loader/archive uses assertions; optimized Python refused')
from pathlib import Path
import argparse,hashlib,json,struct,subprocess,sys
D=Path(__file__).resolve().parent;ROOT=D.parents[4];PRIVATE=ROOT/'srwf-recovery/private';P=PRIVATE/'native-entry-reconstruction';F=PRIVATE/'reconstruction-v5'
sys.path[:0]=[str(PRIVATE/'astra-common-converter/all65-package'),str(P/'loader'),str(P/'compact31'),str(F),str(PRIVATE/'astra-common-converter/common-current')]
import archive,loader_index as loader,disc_layout_compact as disc,suite
from prepare_canonical_candidate import verify_candidate
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(b,msg):
 if not b:raise ValueError(msg)
EXPECT={'matrix':('link-v6','9f5bd0b4370afa16664cfdc8c5f50c24b6f78341b456c9f4da78eac794d41e62','4b948f7f207989f1f05b71549a7fc8c5560b48561174fffa0314b7680fb58b2f'), 'dry':('link-dry-v1','9eb5c78b85923ccff055df2d44c6f99eb334d82a08a6633778f32a27a860c3a5','549c7a4861be3366667af63abe2fc5e6f32e1b1a3c05dfaa840e9a68a10ba0c7')}
CID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab';CERT='5e686c1aa8e97bdf7fda588d9e2a2ee85f6ee39ce206fd9ce7ebba23b29e6843';VH='1e08b546ac4c2432bcc2c3e539e2a72b1a1ba403529ac75ae76e0fe6a2f0817f';VB='e220d96cbbfc058d54abb5058fb601c78a6ecdaf7599f1ea49f4f37eb901128f'
MAPPING={'scope':'Private local diagnostic only: exact SoundSelect No18 -> PS archive14 -> SS registration10; not a formal PS/SS song mapping','entries':[{'ps_archive_entry':14,'ss_record':10}]+[{'ps_archive_entry':k,'ss_record':v} for k,v in ((15,8),(16,9),(17,14),(18,61))]}
def core_from_elf(elf):
 data=elf.read_bytes();sy={f[2]:int(f[0],16)for line in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=line.split())==3}
 need(struct.unpack_from('<I',data,24)[0]==sy['srwf_psf_init'],'ELF entry');shoff=struct.unpack_from('<I',data,32)[0];ent,n,names_i=struct.unpack_from('<HHH',data,46);rows=[struct.unpack_from('<10I',data,shoff+i*ent)for i in range(n)];namesrow=rows[names_i];names=data[namesrow[4]:namesrow[4]+namesrow[5]]
 sections={names[r[0]:].split(b'\0')[0].decode():r for r in rows};alloc=[r for r in rows if r[2]&2 and r[5]];base=min(r[3]for r in alloc);end=max(r[3]+r[5]for r in alloc);need(base==0x80200000 and end<=0x80600000,'resident bounds')
 core=bytearray((end-base+2047)&~2047)
 for r in alloc:
  if r[1]==1:core[r[3]-base:r[3]-base+r[5]]=data[r[4]:r[4]+r[5]]
  else:need(r[1]==8,'unrecognized allocated section')
 need(len(core)<=530160,'resident scoped capacity')
 return bytes(core),sy,sections

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=tuple(EXPECT),required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();out=args.out.resolve();need(D in out.parents and not out.exists(),'fresh private output required')
 ln,eh,bid=EXPECT[args.mode];link=D/ln;report=json.loads((link/'link-report.json').read_text());elf=link/'candidate.elf';need(sha(elf.read_bytes())==eh==report['elf_sha256'] and report['build_id']==bid and report['certificate_sha256']==CERT and report['staged_vh_sha256']==VH,'final linked identity')
 suite.verify_sources();verify_candidate(F/'canonical-candidate-v3',CID)
 for p,h in report['source_sha256'].items():need(sha((ROOT/p).read_bytes())==h,'linked source identity changed: '+p)
 # Recompute private source certificate and stage fresh, then require exact VH.
 stage=D/(out.name+'-fresh-stage');subprocess.run([sys.executable,str(D/'stage_record.py'),'--record','10','--policy','checked_memoryless_dsp_linear_matrix_v1','--out',str(stage)],check=True)
 stage_report=json.loads((stage/'stage-report.json').read_text());need(stage_report['certificate_sha256']==CERT and stage_report['staged_vh_sha256']==VH and stage_report['sample_sha256']==VB,'fresh certificate/VAB mismatch')
 vh=(stage/'staged.vh').read_bytes();vb=(F/'canonical-candidate-v3/cache/record-10/samples.adpcm').read_bytes();need(sha(vh)==VH and sha(vb)==VB and len(vb)==106800,'VAB content mismatch')
 core,sy,sections=core_from_elf(elf);need(len(core)==report['resident_bytes'],'linked size mismatch')
 inputs=F/'mapping-inventory/inputs/ps-f/files';target=(inputs/'SLPS_017.27').read_bytes();need(sha(target)==loader.ORIGINAL_SHA,'original executable hash')
 patches=[];word=lambda a:struct.unpack_from('<I',target,a-0x80010000+2048)[0]
 native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
 calls=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(x,'volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'close')for x in [0x8005419c,0x800545d8,0x80054de0]]
 for a,n in calls:
  pre=0x0c000000|((native[n]>>2)&0x3ffffff);need(word(a)==pre,'original call preimage');patches.append((a,pre,0x0c000000|((sy['srwf_psf_'+n]>>2)&0x3ffffff)))
 for a,n,x,y in [(0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)]:
  need((word(a),word(a+4))==(x,y),'original trampoline preimage');patches.extend([(a,x,0x08000000|((sy[n]>>2)&0x3ffffff)),(a+4,y,0)])
 need(len(patches)==19,'hook count');boot={'patches':patches,'init_entry':sy['srwf_psf_init'],'code_ranges':[[sections['.text'][3],sections['.text'][3]+sections['.text'][5]]],'zero_ranges':[[sy['__bss_start'],sy['__bss_end']]],'index_source':sy['measured_index_table_reservation']}
 original=(PRIVATE/'media-recovered/disc.bin').read_bytes();cue=(PRIVATE/'media-recovered/disc.cue').read_bytes();banks={10:(vh,vb)}
 for rec in (8,9,14,61):
  folder=F/f'canonical-candidate-v3/cache/record-{rec}';banks[rec]=((folder/'staged.vh').read_bytes(),(folder/'samples.adpcm').read_bytes())
 # Existing exact-original sector, archive, patch, EDC/ECC and CDDA guards.
 changes,expected=disc.plan(original,cue,mapping_document=MAPPING,banks=banks,core_template=core,boot_spec=boot)
 actual=disc.validate(original,cue,changes,mapping_document=MAPPING,banks=banks,core_template=core,boot_spec=boot);need(expected==actual,'in-memory independent validation differs')
 need(actual['unselected_archive_payloads_byte_identical'] and actual['all_other_file_lbas_and_bytes_unchanged'] and actual['cdda_and_final_gap_byte_identical'],'unrelated payload preservation')
 out.mkdir();dest=out/('SRWF_DSP2_'+args.mode+'_diagnostic.bin');h=hashlib.sha256()
 with dest.open('xb') as f:
  for i in range(len(original)//2352):f.write(changes.get(i,original[i*2352:(i+1)*2352]))
 # Independently reread every saved sector against the source/patch plan.
 with dest.open('rb') as f:
  for i in range(len(original)//2352):
   data=f.read(2352);need(data==changes.get(i,original[i*2352:(i+1)*2352]),'saved sector readback mismatch');h.update(data)
  need(not f.read(1),'unexpected trailing media bytes')
 # Parse saved on-disc archive independently; verify exact selected marker/VH/VB.
 lay=actual['layout'];start=lay['bgm_extent'][0];size=lay['bgm_directory_bytes'];data=bytearray()
 with dest.open('rb') as f:
  for i in range((size+2047)//2048):f.seek((start+i)*2352+24);data.extend(f.read(2048))
 packed=bytes(data[:size]);rows=archive.inspect(packed);row=rows[14];payload=packed[row['start']:row['end']];vhpos=struct.unpack_from('<I',payload,0)[0];vbpos=4+struct.unpack_from('<I',payload,4)[0]
 need(payload[28:36]==b'SFTR'+bytes((2,10,0,0xa7^10)),'actual selected marker mismatch');need(sha(payload[vhpos:vbpos])==VH and sha(payload[vbpos:])==VB,'actual selected VH/VB mismatch')
 # All 79 other archive payloads must equal the already-verified five-family
 # baseline. This includes its four intentionally retained replacements.
 baseline=(PRIVATE/'family-pack-work/build-01/BGM.BIN').read_bytes();base_report=json.loads((PRIVATE/'family-pack-work/build-01/media-preparation.json').read_text());need(sha(baseline)==base_report['archive']['archive_sha256'],'family baseline archive identity');oldrows=archive.inspect(baseline)
 for i in range(80):
  if i==14:continue
  old=oldrows[i];new=rows[i];need(baseline[old['start']:old['end']]==packed[new['start']:new['end']],'non-target family archive payload changed')

 cue_out='FILE "'+dest.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n';dest.with_suffix('.cue').write_text(cue_out)
 verify_candidate(F/'canonical-candidate-v3',CID);suite.verify_sources()
 result={'status':'PRIVATE_DIAGNOSTIC_MEDIA_GUARDS_PASS_NOT_BOOTED','mode':args.mode,'technical_mapping':MAPPING,'original_sha256':sha(original),'elf_sha256':eh,'build_id':bid,'certificate_sha256':CERT,'vh_sha256':VH,'vb_sha256':VB,'vb_bytes':len(vb),'resident_bytes':len(core),'output_sha256':h.hexdigest(),'output_bytes':dest.stat().st_size,'selected_marker_vh_vb_independent_disk_readback':True,'other_archive_payloads_match_verified_family_baseline':79,'unselected_original_archive_payloads_unchanged':75,'other_files_and_cdda_unchanged':True,'all_saved_sectors_reread':True,'layout':lay,'changed_sectors':actual['changed_sector_count'],'limits':['Technical cue only; no formal song mapping','Not yet booted, heard or gameplay/SE/voice accepted','Source 44100Hz dispatch bound remains conditional, target physical clock unproven','Local original-derived media must never be published']}
 (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
