"""Isolated executable link/provenance fixture; no disc/media/audio/GUI output."""
if not __debug__:raise RuntimeError('Checked staging requires assertions in upstream candidate verifier; optimized Python refused')
from pathlib import Path
import argparse,hashlib,json,struct,subprocess,sys,os,concurrent.futures
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[4];WORK=HERE.parents[1];P=ROOT/'srwf-recovery/private/native-entry-reconstruction';F=P.parent/'reconstruction-v5';A=P.parent/'astra-common-converter';Q=HERE.parent/'isolated-runtime-probe';R=Q/'resident-probe'
sys.path[:0]=[str(WORK),str(F),str(A/'common-current')]
import build_family_pack as family
from build_mips import FLAGS,suite
from catalog import section
from mips import opcode_scan
from prepare_canonical_candidate import verify_candidate
RECORDS=(7,8,9,10,14,61);family.RECORDS=RECORDS
CID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
def need(x,msg):
 if not x:raise ValueError(msg)
def links(records,certified):
 need(len(set(records))==len(records),'duplicate catalog record')
 need(type(certified) is int and records.count(certified)==1,'certified song missing/duplicated')
 return ['{&technical_songs[%d],%s}'%(i,'&record_effect' if r==certified else '0') for i,r in enumerate(records)]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);args=ap.parse_args();out=args.out.resolve();need(HERE in out.parents and not out.exists(),'fresh private output required')
 need(links(RECORDS,10)[RECORDS.index(10)].endswith('&record_effect}'),'association')
 for bad in ((7,8),(10,10)):
  try:links(bad,10)
  except ValueError:pass
  else:raise ValueError('association negative failed')
 lock=suite.verify_sources();candidate=F/'canonical-candidate-v3';verify_candidate(candidate,CID)
 # Always rebuild certificate and stage from original inputs, never loaded success JSON.
 stage=HERE/(out.name+'-asset-stage');subprocess.run([sys.executable,str(HERE/'stage_record.py'),'--record','10','--policy','checked_memoryless_dsp_linear_matrix_v1','--out',str(stage)],check=True)
 cert=json.loads((stage/'certificate.json').read_text());result=json.loads((stage/'stage-report.json').read_text());need(cert['record']==10 and result['record']==10 and cert['certificate_sha256']==result['certificate_sha256'],'stage identity')
 certid=cert['certificate_sha256'];need(cert['entry_count']==23,'unexpected sidecar count')
 # Bind modified runtime sources and the recomputed certificate/staged-VH to a new
 # caller-authenticated build id. Final ELF/source hashes remain separately reported.
 sources=[]
 for src in suite.SOURCES:
  if src.name in ('common_player_v2.c','resident_bank.c'):src=R/src.name
  elif src.name in ('lfo_player.c','layer_profile_v2.c'):src=Q/src.name
  elif src.name=='srwf_layer_native.c':src=P/'src'/src.name
  elif src.name=='srwf_native_voice.c':src=P/'src/native_voice_fade.c'
  sources.append(src)
 sources += [suite.D/'srwf_freestanding.c',R/'common_runtime.c',P/'src/common_entry.c']+list(sorted((P/'src').glob('*.S')))
 extra=[P/'src/common_player_v2.h',P/'src/common_runtime.h',P/'src/srwf_layer_native.h',Q/'layer_profile_v2.h',Q/'lfo_player.h',R/'resident_bank.h',R/'resident_bank_internal.h',R/'common_player_v2.h',R/'common_runtime.h',HERE/'stage_record.py',HERE/'link_candidate.py',HERE.parent/'certificate/checked_dsp2.py',WORK/'build_family_pack.py',A/'common-current/SOURCE_LOCK.json']
 source_hash={str(p.relative_to(ROOT)):suite.sha(p.read_bytes()) for p in sources+extra}
 seed=dict(schema='checked-dsp2-local-link-v1',canonical=CID,certificate=certid,staged_vh=result['staged_vh_sha256'],records=RECORDS,sources=source_hash)
 build_id=hashlib.sha256(json.dumps(seed,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 out.mkdir();desc=candidate/'evidence/descriptors';cache=candidate/'cache'
 assets=family.compact_assets((desc/'all65_assets.c').read_text()).replace('#include "layer_player.h"','#include "common_player_v2.h"').replace('struct slr_pool measured_lfo_pool;','').replace('uint8_t measured_bridge_state_capacity[2048];','')
 assets+='const struct sr_resident_entry catalog_entries[65] = {\n'+',\n'.join('{&technical_songs[%d],&technical_assets[%d],r%d_source_lfo,&measured_source_tables}'%(i,i,r)for i,r in enumerate(RECORDS))+'\n};\n'
 assets+='extern const struct slp2_effect record_effect;\nconst struct sr_resident_effect_link catalog_effect_links[65] = {\n'+',\n'.join(links(RECORDS,cert['record']))+'\n};\n'
 assets+='const uint8_t catalog_build_id[32]={'+','.join(str(x)for x in bytes.fromhex(build_id))+'};\n'
 refused={18,23,32,35,40,41,45,46,49,52,53,54,62};assets+='const uint8_t catalog_vab_admitted[65]={'+','.join(str(int(i not in refused))for i in range(65))+'};\n'
 (out/'assets.c').write_text(section(assets));(out/'effect-sidecar.c').write_text(section((stage/'effect-sidecar.c').read_text()))
 (out/'streams.S').write_text(family.compact_streams((desc/'streams.S').read_text()).replace('.section .rodata.source_streams,"a",@progbits','.section srconst,"a",@progbits'))
 sources += [out/'assets.c',out/'effect-sidecar.c',out/'streams.S']
 for i in RECORDS:
  p=out/f'profile-{i}.c';p.write_text(section((cache/f'record-{i}/profile.c').read_text()));sources.append(p)
 ld=out/'resident.ld';ld.write_text('''ENTRY(srwf_psf_init)
SECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) }
 . = ALIGN(16); __start_srconst = .; srconst : { *(srconst) } __stop_srconst = .;
 .data : { *(.data*) } .got : { *(.got*) } . = ALIGN(16); __bss_start = .;
 .bss : { *(.bss*) *(COMMON) } . = ALIGN(16); __bss_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) }
 ASSERT(__bss_end <= 0x80600000, "resident exceeds saved loader contract") }
''')
 z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';need(suite.sha(z.read_bytes())==lock['zig_binary_sha256'],'toolchain hash')
 env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(out/'zig-local-cache'));inc=sum([['-I',str(x)]for x in [R,Q,P/'src',*suite.INCLUDES]],[]);objects=[out/f'{i}-{p.stem}.o'for i,p in enumerate(sources)]
 def compile_(pair):
  src,obj=pair;subprocess.run([str(z),'cc',*FLAGS,*inc,'-c',str(src),'-o',str(obj)],env=env,check=True);return opcode_scan(obj)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:scans=list(pool.map(compile_,zip(sources,objects)))
 elf=out/'candidate.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-T,'+str(ld),'-Wl,-e,srwf_psf_init',*map(str,objects),'-o',str(elf)],env=env,check=True)
 need(not subprocess.check_output(['nm','-u',str(elf)]).strip(),'unresolved symbols')
 sy={f[2]:int(f[0],16)for line in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=line.split())==3};data=elf.read_bytes();shoff=struct.unpack_from('<I',data,32)[0];ents,n=struct.unpack_from('<HH',data,46);sections=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)];need(struct.unpack_from('<I',data,24)[0]==sy['srwf_psf_init'],'ELF entry mismatch')
 def read(addr,n):
  for x in sections:
   if x[1]==1 and x[3]<=addr and addr+n<=x[3]+x[5]:return data[x[4]+addr-x[3]:x[4]+addr-x[3]+n]
  raise ValueError('linked address outside file-backed section')
 for i,record in enumerate(RECORDS):
  song,fx=struct.unpack('<II',read(sy['catalog_effect_links']+8*i,8));entry_song=struct.unpack('<I',read(sy['catalog_entries']+16*i,4))[0]
  need(song==entry_song and fx==(sy['record_effect'] if record==cert['record'] else 0),'linked association mismatch')
 rows,count,policy=struct.unpack('<III',read(sy['record_effect'],12));need(count==len(cert['entries']) and policy==1,'linked sidecar header')
 for i,e in enumerate(cert['entries']):
  l,r,active,pan,tl=struct.unpack('<IIBBB',read(rows+12*i,11));need((l,r,active,pan,tl)==tuple(e[k]for k in ('left_q16','right_q16','active','expected_pan','minimum_tl')),'linked sidecar row')
 for ptr,size in ((sy['catalog_effect_links'],len(RECORDS)*8),(sy['record_effect'],12),(rows,count*12)):
  need(sy['__start_srconst']<=ptr and ptr+size<=sy['__stop_srconst'],'sidecar outside immutable region')
 end=sy['__bss_end'];resident=(end-0x80200000+2047)&~2047;need(resident<=530160 and end<=0x80600000,'loader/resident capacity')
 verify_candidate(candidate,CID);suite.verify_sources();need(all(suite.sha((ROOT/p).read_bytes())==v for p,v in source_hash.items()),'source changed during build')
 report=dict(status='PRIVATE_CHECKED_EFFECT_LINK_FIXTURE_PASS_NOT_MEDIA_OR_AUDIO',record=cert['record'],certificate_sha256=certid,staged_vh_sha256=result['staged_vh_sha256'],build_id=build_id,elf_sha256=suite.sha(data),records=RECORDS,linked_entries=count,linked_associations=len(RECORDS),resident_bytes=resident,capacity_bytes=530160,margin_bytes=530160-resident,all_mips_opcode_scans=len(scans),unresolved=[],source_sha256=source_hash,limits=['ELF fixture only: no FCORE/disc/media/audio/GUI','No actual game code hook or hardware execution','Build identity is loader-authenticated by caller, not a runtime hash','Physical timing and external-bus assumptions remain open'])
 (out/'link-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('source_sha256','limits')},indent=2))
if __name__=='__main__':main()
