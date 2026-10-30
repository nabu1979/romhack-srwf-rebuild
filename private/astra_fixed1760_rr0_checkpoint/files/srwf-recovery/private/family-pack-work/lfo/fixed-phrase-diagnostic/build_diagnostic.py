"""Build-only isolated F family phrase diagnostic; NEVER media/GUI/production.

Every dependency is hash-bound; no original/baseline file is modified. The
output must be a fresh child of this private diagnostic directory. This build
requires separate linked runtime, allocator, loader and independent review.
"""
from pathlib import Path
import argparse, concurrent.futures, hashlib, json, os, struct, subprocess, sys
import route_plan as route, vab_stage, derive_profile as derive

P=Path(__file__).resolve().parent;ROOT=route.ROOT;A=route.TOOLS
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'))
from build_mips import FLAGS,suite
from prepare_canonical_candidate import verify_candidate

CANONICAL='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
BASE=derive.BASE;PRIVATE=ROOT/'srwf-recovery/private';N=PRIVATE/'native-entry-reconstruction';RECORDS=(7,8,9,14,61)
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)

def verify_generated(path,expected_manifest_sha,plan):
 path=path.resolve();need(P.resolve() in path.parents and path.is_dir(),'private generated input')
 mbytes=(path/'manifest.json').read_bytes();need(sha(mbytes)==expected_manifest_sha,'manifest file hash')
 m=json.loads(mbytes);identity=m.pop('identity_sha256');need(sha(canon(m))==identity,'manifest internal identity');m['identity_sha256']=identity
 need(m['policy']=='record14_three_chosen_phase_full_source_tail_half_rate_diagnostic_v1','policy')
 need(m['native_pitch']==2048 and m['stored_rate']==22050 and m['source_sha256']==plan['source_sha256'],'policy/source identity')
 for rel,h in m['dependencies_sha256'].items():
  q=(ROOT/rel).resolve();need(ROOT.resolve() in q.parents and q.is_file() and sha(q.read_bytes())==h,'dependency identity '+rel)
 clips=[]
 for name,row,expected in zip('ABC',m['phrases'],plan['routes']):
  need(row['name']==name and row['route']==expected,'phrase/route association')
  filename='phrase-'+name+'.adpcm';b=(path/filename).read_bytes();rec=row['files'][filename]
  need(len(b)==rec['bytes'] and sha(b)==rec['sha256'],'phrase bytes')
  clips.append(b)
 need(len(clips)==len(m['phrases'])==len(plan['routes'])==3,'phrase count')
 return m,clips

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--manifest-sha256',required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 out=args.out.resolve();need(P.resolve() in out.parents and not out.exists(),'fresh private output directory')
 lock=suite.verify_sources();verify_candidate(PRIVATE/'reconstruction-v5/canonical-candidate-v3',CANONICAL)
 plan=route.load();base=derive.load_base();manifest,clips=verify_generated(args.input,args.manifest_sha256,plan)
 baseline=json.loads((BASE/'build.json').read_text());need(baseline['resident_sha256']=='e13c88e38a85f3c982368a9857fa620bb3858def1f936871927da6e312dac9fe','baseline identity')
 need(sha((BASE/'FCORE.BIN').read_bytes())==baseline['resident_sha256'],'baseline core bytes')
 need(sha((BASE/'resident.ld').read_bytes())=='c628a60576599b40b33abbf07cf3af84957a458f5c383b5b2ef392b3c7b51df6','baseline linker identity')
 # Authenticate every source used for the original baseline; paths inside root.
 for rel,h in baseline['source_sha256'].items():
  q=(ROOT/rel).resolve();need(ROOT.resolve() in q.parents and q.is_file() and sha(q.read_bytes())==h,'baseline source '+rel)
 first,fr=route.rewrite_stream((route.CACHE/'first.sfsc').read_bytes(),'first',plan)
 steady,sr=route.rewrite_stream((route.CACHE/'steady.sfsc').read_bytes(),'loop',plan)
 vh,vb,bank=vab_stage.stage((route.CACHE/'staged.vh').read_bytes(),(route.CACHE/'samples.adpcm').read_bytes(),clips,plan)
 metadata=derive.derive_metadata(base['metadata-14.bin'],plan);profile=derive.derive_profile(base['profile-14.c'],plan)
 identity_spec={'kind':'fixed3_private_diagnostic_not_canonical','canonical_parent':CANONICAL,
   'waveform_identity':manifest['identity_sha256'],'route_plan_sha256':sha(canon(plan)),
   'source_sha256':{f:sha((P/f).read_bytes()) for f in ('route_plan.py','vab_stage.py','derive_profile.py','build_diagnostic.py')},
   'first_sha256':sha(first),'steady_sha256':sha(steady),'metadata_sha256':sha(metadata),'profile_sha256':sha(profile),
   'vh_sha256':sha(vh),'vb_sha256':sha(vb),'baseline_linker_sha256':sha((BASE/'resident.ld').read_bytes())}
 cid=hashlib.sha256(canon(identity_spec)).digest();need(cid.hex()!=CANONICAL,'diagnostic identity distinct')
 assets=derive.derive_assets(base['assets.c'],plan,cid)
 out.mkdir(parents=True,exist_ok=False)
 for name,content in (('first.sfsc',first),('steady.sfsc',steady),('metadata-14.bin',metadata),('profile-14.c',profile),('assets.c',assets),('staged.vh',vh),('samples.adpcm',vb)):(out/name).write_bytes(content)
 (out/'streams.S').write_bytes(derive.rewrite_stream_assembly(base['streams.S'],out/'first.sfsc',out/'steady.sfsc',out/'metadata-14.bin'))
 (out/'resident.ld').write_bytes((BASE/'resident.ld').read_bytes())
 z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';need(sha(z.read_bytes())==lock['zig_binary_sha256'],'compiler identity')
 sources=[]
 for src in suite.SOURCES:
  if src.name in ('common_player_v2.c','srwf_layer_native.c'):src=N/'src'/src.name
  elif src.name=='srwf_native_voice.c':src=N/'src/native_voice_fade.c'
  sources.append(src)
 sources += [suite.D/'srwf_freestanding.c',N/'src/common_runtime.c',N/'src/common_entry.c']+list(sorted((N/'src').glob('*.S')))+[out/'assets.c',out/'streams.S']
 for record in RECORDS:sources.append(out/'profile-14.c' if record==14 else BASE/f'profile-{record}.c')
 need(len(sources)==38,'expected exact source count')
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local-cache'))
 inc=sum([['-I',str(x)] for x in [N/'src',*suite.INCLUDES]],[])
 objs=[out/f'{i}-{src.stem}.o' for i,src in enumerate(sources)]
 def compile_one(pair):
  src,obj=pair;subprocess.run([str(z),'cc',*FLAGS,*inc,'-c',str(src),'-o',str(obj)],env=env,check=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(compile_one,zip(sources,objs)))
 for i,obj in enumerate(objs):
  if i not in (31,32,36):
   original=BASE/obj.name;need(original.is_file() and obj.read_bytes()==original.read_bytes(),'unchanged object '+obj.name)
 elf=out/'resident.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-T,'+str(out/'resident.ld'),*map(str,objs),'-o',str(elf)],env=env,check=True)
 need(not subprocess.check_output(['nm','-u',str(elf)]).strip(),'unresolved symbols')
 sy={f[2]:int(f[0],16) for line in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines() if len(f:=line.split())==3}
 data=elf.read_bytes();shoff=struct.unpack_from('<I',data,32)[0];ents,n,strings=struct.unpack_from('<HHH',data,46)
 rows=[struct.unpack_from('<10I',data,shoff+i*ents) for i in range(n)];namesrow=rows[strings];names=data[namesrow[4]:namesrow[4]+namesrow[5]]
 sections={names[r[0]:].split(b'\0')[0].decode():r for r in rows};alloc=[r for r in rows if r[2]&2 and r[5]]
 start=min(r[3] for r in alloc);end=max(r[3]+r[5] for r in alloc);need(start==0x80200000 and end-0x80200000<=530160,'resident bounds')
 image=bytearray((end-start+2047)&~2047)
 for r in alloc:
  if r[1]==1:image[r[3]-start:r[3]-start+r[5]]=data[r[4]:r[4]+r[5]]
  else:need(r[1]==8,'unexpected alloc section')
 (out/'FCORE.BIN').write_bytes(image)
 report={'status':'PRIVATE_LINKED_NOT_RUNTIME_OR_MEDIA_VALIDATED','candidate_identity':cid.hex(),'identity_spec':identity_spec,
  'descriptor_records':list(RECORDS),'generic_driver_unchanged':True,'unchanged_objects_verified':35,
  'resident_bytes':len(image),'resident_sha256':sha(image),'elf_sha256':sha(data),'symbols':sy,
  'code_ranges':[[sections['.text'][3],sections['.text'][3]+sections['.text'][5]]],
  'zero_ranges':[[sy['__bss_start'],sy['__bss_end']]],'immutable_bytes':sy['__stop_srconst']-sy['__start_srconst'],
  'phrase_manifest_sha256':args.manifest_sha256,'route_rewrites':{'first':fr,'steady':sr},'bank':bank,
  'limits':['Private link only, not loader/allocator/voice/audio or GUI qualification.',
            'One bounded record14 chosen-phase 22.05k approximation, not whole-F or default adoption.',
            'Original sample bank retained; intended SE/reverb coexistence still requires proof.']}
 (out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ('status','candidate_identity','resident_bytes','resident_sha256','unchanged_objects_verified')},indent=2))
if __name__=='__main__':main()
