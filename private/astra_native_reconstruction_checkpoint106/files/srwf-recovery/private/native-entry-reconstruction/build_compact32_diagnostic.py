"""NEW explicit record32 bus4 diagnostic build; NOT canonical or recovered old-v5 policy.
Generic production objects must equal full65. Both EON/dry use identical resident.
"""
from pathlib import Path
import sys,os,json,struct,hashlib,subprocess,argparse,concurrent.futures,re
P=Path(__file__).resolve().parent;F=P.parent/'reconstruction-v5';A=P.parent/'astra-common-converter'
sys.path.insert(0,str(F));from build_mips import FLAGS,suite
sys.path.insert(0,str(A/'common-current'));from catalog import section
from prepare_canonical_candidate import verify_candidate
CID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
def compact_assets(source):
 lines=source.splitlines(); keep=[]
 for line in lines:
  if re.search(r'\br(?!32_)[0-9]+_|\brecord(?!32_)[0-9]+_',line):
   if line.startswith('static const struct sr_song technical_songs'):
    row=re.search(r'\{32,SR_LAYER_V2,[^{}]+\}',line).group(0)
    keep.append('static const struct sr_song technical_songs[1]={'+row+'};')
   elif line.startswith('static const struct lp_assets technical_assets'):
    row=re.search(r'\{&technical_songs\[32\],[^{}]+\}',line).group(0).replace('technical_songs[32]','technical_songs[0]')
    keep.append('static const struct lp_assets technical_assets[1]={'+row+'};')
   continue
  keep.append(line.replace('technical_bank={technical_songs,65}','technical_bank={technical_songs,1}').replace('i<65','i<1'))
 return '\n'.join(keep)+'\n'
def compact_streams(source):
 parts=source.split('.balign 4\n')
 return parts[0]+''.join('.balign 4\n'+p for p in parts[1:] if re.match(r'.global (r32_|source_)',p))
def main():
 if sys.flags.optimize:raise RuntimeError('Assertions must remain enabled')
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--diagnostic-admit-record32',action='store_true',required=True);args=ap.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
 lock=suite.verify_sources();candidate=F/'canonical-candidate-v3';verify_candidate(candidate,CID);desc=candidate/'evidence/descriptors';cache=candidate/'cache'
 z=suite.ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
 assets=compact_assets((desc/'all65_assets.c').read_text()).replace('#include "layer_player.h"','#include "common_player_v2.h"').replace('struct slr_pool measured_lfo_pool;','').replace('uint8_t measured_bridge_state_capacity[2048];','')
 assets+='const struct sr_resident_entry catalog_entries[65] = {\n'+',\n'.join('{&technical_songs[0],&technical_assets[0],r32_source_lfo,&measured_source_tables}' for i in range(1))+'\n};\n'
 assets+='const uint8_t catalog_build_id[32]={'+','.join(str(x)for x in bytes.fromhex(CID))+'};\n'
 canonical_refused={10,18,23,32,35,40,41,45,46,49,52,53,54,62}
 refused=canonical_refused-{32} # Explicit compile-time diagnostic admission only; canonical sources untouched.
 assets+='#if !defined(SRWF_DIAGNOSTIC_ADMIT_RECORD32) || SRWF_DIAGNOSTIC_ADMIT_RECORD32 != 1\n#error Explicit_record32_diagnostic_compiletime_admission_required\n#endif\n'
 assets+='const uint8_t catalog_vab_admitted[65]={'+','.join(str(int(i not in refused))for i in range(65))+'};\n'
 (out/'assets.c').write_text(section(assets));(out/'streams.S').write_text(compact_streams((desc/'streams.S').read_text()).replace('.section .rodata.source_streams,"a",@progbits','.section srconst,"a",@progbits'))
 sources=[]
 for src in suite.SOURCES:
  if src.name in ('common_player_v2.c','srwf_layer_native.c'):src=P/'src'/src.name
  elif src.name=='srwf_native_voice.c':src=P/'src/native_voice_fade.c'
  sources.append(src)
 sources += [suite.D/'srwf_freestanding.c',P/'src/common_runtime.c',P/'src/common_entry.c']+list(sorted((P/'src').glob('*.S')))+[out/'assets.c',out/'streams.S']
 for i in [32]:
  p=out/f'profile-{i}.c';p.write_text(section((cache/f'record-{i}/profile.c').read_text()));sources.append(p)
 ld=out/'resident.ld';ld.write_text('''ENTRY(srwf_psf_init)
SECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) }
 . = ALIGN(16); __start_srconst = .; srconst : { *(srconst) } __stop_srconst = .;
 .data : { *(.data*) } .got : { *(.got*) } . = ALIGN(16); __bss_start = .;
 .bss : { *(.bss*) *(COMMON) } . = ALIGN(16); __bss_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) }
 ASSERT(__bss_end <= 0x80600000, "resident exceeds saved 4MiB loader contract") }
''')
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local-cache'));inc=sum([['-I',str(x)]for x in [P/'src',*suite.INCLUDES]],[]);objects=[out/f'{i}-{src.stem}.o'for i,src in enumerate(sources)]
 def comp(pair):
  src,obj=pair;subprocess.run([str(z),'cc',*FLAGS,*(['-DSRWF_DIAGNOSTIC_ADMIT_RECORD32=1'] if src==out/'assets.c' else []),*inc,'-c',str(src),'-o',str(obj)],env=env,check=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:list(pool.map(comp,zip(sources,objects)))
 proof=[]
 for name,_,_ in json.loads((P/'compact31/generic-objects-proof.json').read_text()):
  obj=out/name;data=obj.read_bytes();equal=data==(P/'build-01'/name).read_bytes();assert equal,('Generic production object differs',name);proof.append([name,suite.sha(data),equal])
 assert len(proof)==31
 (out/'generic-objects-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 elf=out/'resident.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],env=env,check=True)
 assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
 sy={f[2]:int(f[0],16)for l in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=l.split())==3}
 data=elf.read_bytes();shoff=struct.unpack_from('<I',data,32)[0];ents,n,strings=struct.unpack_from('<HHH',data,46);rows=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)];namesrow=rows[strings];names=data[namesrow[4]:namesrow[4]+namesrow[5]];sections={names[r[0]:].split(b'\0')[0].decode():r for r in rows};alloc=[r for r in rows if r[2]&2 and r[5]];base=min(r[3]for r in alloc);end=max(r[3]+r[5]for r in alloc);assert base==0x80200000 and end<=0x80600000
 image=bytearray((end-base+2047)&~2047)
 for r in alloc:
  if r[1]==1:image[r[3]-base:r[3]-base+r[5]]=data[r[4]:r[4]+r[5]]
  else:assert r[1]==8
 (out/'FCORE.BIN').write_bytes(image)
 report={'status':'LINKED_NOT_YET_EXECUTION_TESTED','candidate_identity':CID,'descriptor_records':[32],'generic_driver_unchanged':True,'diagnostic_admission':{'record':32,'explicit_flag':True,'assets_compiletime_macro':'SRWF_DIAGNOSTIC_ADMIT_RECORD32=1','policy_pair':['live_bus4_binary_native_eon_diagnostic_v1','live_bus4_dry_control_diagnostic_v1'],'canonical_refused_records':sorted(canonical_refused),'canonical_admission_unchanged':'51/14','not_recovered_old_v5_policy':True},'resident_bytes':len(image),'resident_sha256':suite.sha(image),'elf_sha256':suite.sha(data),'symbols':sy,'code_ranges':[[sections['.text'][3],sections['.text'][3]+sections['.text'][5]]],'zero_ranges':[[sy['__bss_start'],sy['__bss_end']]],'immutable_bytes':sy['__stop_srconst']-sy['__start_srconst'],'vab_admitted_records':[i for i in range(65)if i not in refused],'vab_refused_records':sorted(refused),'source_sha256':{str(s.relative_to(suite.ROOT)):suite.sha(s.read_bytes())for s in sources},'flags':FLAGS,'limits':['Only record32 descriptor; same generic code as full65 build; technical PS14 cue only; no formal mapping','Nominal sample clock735 per60Hz tail, not measured physical time','No media/GUI/audio proof;record14 high-frequencyLFO unresolved;record9 conditional735/1470 callback contract']}
 (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in('symbols','source_sha256','flags')},indent=2))
if __name__=='__main__':main()
