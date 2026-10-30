"""Private in-memory archive and exact loader model. NO full disc image or GUI.

Writes private bound-core/archive/loader and reports in fresh output only, not
any baseline. Actual output is not media approval, native allocation or audio.
"""
from pathlib import Path
import contextlib, hashlib, inspect, json, struct, sys
import route1760 as rate
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent));import route_plan as route
PRIVATE=route.ROOT/'srwf-recovery/private';N=PRIVATE/'native-entry-reconstruction';WORK=PRIVATE/'family-pack-work';BUILD=P/'linked-diagnostic-v1'
sys.path[:0]=[str(PRIVATE/'astra-common-converter/all65-package'),str(N/'loader')]
import archive, loader_index as loader, test_loader as t
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 out=P/'dry-v1';need(not out.exists(),'fresh dry output required')
 b=json.loads((BUILD/'build.json').read_text());sy=b['symbols'];core=(BUILD/'FCORE.BIN').read_bytes()
 need(sha(core)==b['resident_sha256']=='5ffdbd8f1c27ec8ae9fc4c252ed25fc74ea3b8973fb69a80930d27f6744e4dfa','exact linked resident')
 need(b['candidate_identity']=='a641ad30e8e3b2921a7ff84457e8a2befd5665248b272047ffd33c3908e4934e','candidate identity')
 inputs=PRIVATE/'reconstruction-v5/mapping-inventory/inputs/ps-f/files';target=(inputs/'SLPS_017.27').read_bytes();original=(inputs/'BGM.BIN').read_bytes()
 need(sha(target)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','original EXE')
 pairs=dict(zip(range(14,19),(7,8,9,14,61)));scope='Private one-rate diagnostic, technical No17->record14; not formal mapping or quality acceptance'
 mapping={'scope':scope,'entries':[{'ps_archive_entry':k,'ss_record':v}for k,v in pairs.items()]}
 cache=PRIVATE/'reconstruction-v5/canonical-candidate-v3/cache'
 banks={r:((cache/f'record-{r}/staged.vh').read_bytes(),(cache/f'record-{r}/samples.adpcm').read_bytes())for r in pairs.values()}
 banks[14]=((BUILD/'staged.vh').read_bytes(),(BUILD/'samples.adpcm').read_bytes())
 need(sha(banks[14][0])==b['bank']['vh_sha256'] and sha(banks[14][1])==b['bank']['vb_sha256'] and len(banks[14][1])==242464,'diagnostic bank')
 packed,ar=archive.repack(original,mapping=pairs,banks=banks,scope=scope,alignment=4)
 prior=(WORK/'build-01/BGM.BIN').read_bytes();old=archive.inspect(prior);new=archive.inspect(packed)
 differing=[i for i,(a,z) in enumerate(zip(old,new))if a['sha256']!=z['sha256']]
 need(differing==[17],'only target archive entry changed')
 patches=[];word=lambda a:struct.unpack_from('<I',target,a-0x80010000+2048)[0]
 native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
 calls=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(x,'volume')for x in (0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8)]+[(x,'stop')for x in (0x80054190,0x800545cc,0x80054dd4)]+[(x,'close')for x in (0x8005419c,0x800545d8,0x80054de0)]
 for address,name in calls:
  pre=0x0c000000|((native[name]>>2)&0x3ffffff);need(word(address)==pre,'native call preimage')
  patches.append((address,pre,0x0c000000|((sy['srwf_psf_'+name]>>2)&0x3ffffff)))
 for a,n,p0,p1 in ((0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)):
  need((word(a),word(a+4))==(p0,p1),'native hook preimage')
  patches.extend([(a,p0,0x08000000|((sy[n]>>2)&0x3ffffff)),(a+4,p1,0)])
 need(len(patches)==19,'native scalar hook count')
 boot={'patches':patches,'init_entry':sy['srwf_psf_init'],'code_ranges':b['code_ranges'],'zero_ranges':b['zero_ranges'],'index_source':sy['measured_index_table_reservation']}
 off=boot['index_source']-0x80200000;need(core[off:off+640]==bytes(640),'index reservation zero')
 bound=core[:off]+packed[:640]+core[off+640:]
 c=loader.make_contract(target,bound,patches,init_entry=boot['init_entry'],code_ranges=boot['code_ranges'],zero_ranges=boot['zero_ranges'],index_source=boot['index_source'],index_archive_size=len(packed),archive_policy='repacked-stop')
 g=loader.generate(c);need(len(c['patches'])==20,'complete loader hook count')
 layout=archive.plan_independent_extent(new_archive_bytes=len(packed),resident_bytes=len(core),bgm_start_lba=1330,old_bgm_bytes=len(original),other_file_spans=[],track2_index00=214414)
 out.mkdir(exist_ok=False);(out/'BGM.BIN').write_bytes(packed);(out/'FCORE.bound.BIN').write_bytes(bound);(out/'SRWFMOD.EXE').write_bytes(g['exe'])
 report={'status':'PRIVATE_DRY_PREPARATION_NOT_MEDIA','mapping':mapping,'archive':ar,'layout':layout,'boot_spec':boot,'contract':c,
  'candidate_identity':b['candidate_identity'],'resident_template_sha256':sha(core),'resident_bound_sha256':sha(bound),
  'wrapper_sha256':sha(g['exe']),'wrapper_code_data_bytes':g['code_data_bytes'],'archive_only_changed_entries':differing,
  'limits':['Local private helper files only; no full disc image or GUI.', 'Not native allocator, playback, phase or audio acceptance.']}
 (out/'media-preparation.json').write_text(json.dumps(report,indent=2)+'\n')
 def fixture(size,block=True):
  need(size==len(bound) and block,'exact model size');return target,bound,c,g
 t.fixture=fixture
 src=inspect.getsource(t.run).replace('aux[4096:4736]',"aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]")
 need(src!=inspect.getsource(t.run),'model adaptation');exec(compile(src,'<fixed1760-exact-loader>','exec'),t.__dict__)
 faults=['none','missing_aux','first_short','short_aux','corrupt_aux','second_corrupt','last_corrupt','short_body','bad_header','corrupt_body','two_mib','copy_corruption','last_preimage','bad_index_before','init_failure','init_index_corrupt','init_scalar_corrupt','init_source_corrupt']
 rows=[]
 with (out/'loader-test.log').open('w') as log,contextlib.redirect_stdout(log):
  for f in faults:rows.append(t.run(len(bound),f));print(f,flush=True)
  rows.append(t.run(len(bound),irq_initial=0))
 final={'status':'PASS_EXACT_DRY_LOADER_MODEL','cases':rows,'resident_sha256':sha(bound),'wrapper_sha256':sha(g['exe']),
  'source_sha256':{str(x):sha(x.read_bytes())for x in (Path(__file__),N/'loader/loader_index.py',N/'loader/test_loader.py')},
  'limits':['BIOS I/O, CRC, native init stubbed; exact model is not game/audio proof.','No full media generated.']}
 (out/'loader-test-report.json').write_text(json.dumps(final,indent=2)+'\n')
 print(json.dumps({'status':final['status'],'cases':len(rows),'resident_sha256':sha(bound),'wrapper_sha256':sha(g['exe']),'archive_sha256':sha(packed),'archive_only_changed_entries':differing},indent=2))
if __name__=='__main__':main()
