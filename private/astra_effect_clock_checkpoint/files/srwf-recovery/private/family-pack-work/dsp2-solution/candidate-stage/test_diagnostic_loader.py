"""Instruction-model test of exact saved diagnostic wrapper/bound resident; no GUI."""
if not __debug__:raise RuntimeError('Instruction fixture requires assertions')
from pathlib import Path
import argparse,sys,json,struct,inspect,hashlib
D=Path(__file__).resolve().parent;ROOT=D.parents[4];PRIVATE=ROOT/'srwf-recovery/private';P=PRIVATE/'native-entry-reconstruction'
sys.path[:0]=[str(D),str(P/'loader')]
import prepare_diagnostic_media as m
import test_loader as t
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def read_iso(path,lba,size):
 out=bytearray()
 with path.open('rb')as f:
  for i in range((size+2047)//2048):f.seek((lba+i)*2352+24);out.extend(f.read(2048))
 return bytes(out[:size])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('matrix','dry'),required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve();need(D in out.parents and not out.exists(),'fresh private output')
 md=D/('media-matrix-v2' if a.mode=='matrix' else 'media-dry-v1');v=json.loads((md/'validation.json').read_text());need(v['status']=='PRIVATE_DIAGNOSTIC_MEDIA_GUARDS_PASS_NOT_BOOTED','media guard report');raw=md/('SRWF_DSP2_'+a.mode+'_diagnostic.bin');need(sha(raw.read_bytes())==v['output_sha256'],'saved media hash')
 link=D/m.EXPECT[a.mode][0];elf=link/'candidate.elf';need(sha(elf.read_bytes())==m.EXPECT[a.mode][1],'final ELF identity');core,sy,sec=m.core_from_elf(elf)
 layout=v['layout'];packed=read_iso(raw,layout['bgm_extent'][0],layout['bgm_directory_bytes']);aux=read_iso(raw,layout['fcore_extent'][0],layout['fcore_directory_bytes']);offset=sy['measured_index_table_reservation']-0x80200000
 need(aux==core[:offset]+packed[:640]+core[offset+640:],'actual bound resident identity')
 target=(PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();need(sha(target)==t.l.ORIGINAL_SHA,'target identity')
 word=lambda x:struct.unpack_from('<I',target,x-0x80010000+2048)[0];native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
 calls=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(x,'volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'close')for x in [0x8005419c,0x800545d8,0x80054de0]];patches=[]
 for addr,name in calls:
  pre=0x0c000000|((native[name]>>2)&0x3ffffff);need(word(addr)==pre,'hook preimage');patches.append((addr,pre,0x0c000000|((sy['srwf_psf_'+name]>>2)&0x3ffffff)))
 for addr,name,x,y in [(0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)]:
  need((word(addr),word(addr+4))==(x,y),'tail preimage');patches.extend([(addr,x,0x08000000|((sy[name]>>2)&0x3ffffff)),(addr+4,y,0)])
 c=t.l.make_contract(target,aux,patches,init_entry=sy['srwf_psf_init'],code_ranges=[[sec['.text'][3],sec['.text'][3]+sec['.text'][5]]],zero_ranges=[[sy['__bss_start'],sy['__bss_end']]],index_source=sy['measured_index_table_reservation'],index_archive_size=len(packed),archive_policy='repacked-stop');g=t.l.generate(c)
 need(read_iso(raw,214264,len(g['exe']))==g['exe'],'saved loader wrapper mismatch')
 def fixture(size,block=True):
  assert size==len(aux) and block
  return target,aux,c,g
 t.fixture=fixture
 src=inspect.getsource(t.run).replace('aux[4096:4736]',"aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]");need(src!=inspect.getsource(t.run),'fixture boundary');exec(compile(src,'<exact-diagnostic-loader-run>','exec'),t.__dict__)
 faults=['none','missing_aux','first_short','short_aux','corrupt_aux','second_corrupt','last_corrupt','short_body','bad_header','corrupt_body','two_mib','copy_corruption','last_preimage','bad_index_before','init_failure','init_index_corrupt','init_scalar_corrupt','init_source_corrupt'];rows=[]
 for fault in faults:rows.append(t.run(len(aux),fault));print(fault,flush=True)
 rows.append(t.run(len(aux),irq_initial=0));out.mkdir();result={'status':'PASS_EXACT_DIAGNOSTIC_LOADER_INSTRUCTION_MODEL','mode':a.mode,'cases':rows,'resident_sha256':sha(aux),'wrapper_sha256':sha(g['exe']),'media_sha256':v['output_sha256'],'limits':['BIOS I/O, CRC, native init are stubbed; not game/audio','No physical clock or SE/voice coexistence claim']};(out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
if __name__=='__main__':main()
