"""Fresh diagnostic-only MAIN readiness probes; unchanged gate/free behavior. No media emission."""
from pathlib import Path
import sys,os,json,struct,subprocess,argparse,concurrent.futures,hashlib
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic');ROOT=P.parents[4];F=ROOT/'srwf-recovery/private/reconstruction-v5';A=F.parent/'astra-common-converter';N=F.parent/'native-entry-reconstruction'
sys.path.insert(0,str(F));from build_mips import FLAGS,suite
sys.path.insert(0,str(A/'common-current'));from catalog import section
from prepare_canonical_candidate import verify_candidate
from mips import opcode_scan
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--compact9',action='store_true');ap.add_argument('--run-id',type=lambda x:int(x,0),required=True);ap.add_argument('--diagnostic-launch-contract',action='store_true',required=True);args=ap.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False);assert 0<args.run_id<=0xffffffff
lock=suite.verify_sources();canonical=F/'canonical-candidate-v3';CID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab';verify_candidate(canonical,CID)
G=P/'converter/generated';cert=json.loads((G/'owned-natural-certificate.json').read_text());assert cert['capability']=='owned-natural-completion-v1' and cert['record']==9
z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
assets=(G/'all65_assets.original-duration.c').read_text()
if args.compact9:
 sys.path.insert(0,str(P.parents[1]));import build_family_pack as compact;compact.RECORDS=(9,);assets=compact.compact_assets(assets)
assets=assets.replace('#include "layer_player.h"','#include "common_player_v2.h"').replace('struct slr_pool measured_lfo_pool;','').replace('uint8_t measured_bridge_state_capacity[2048];','')
assets+='const struct sr_resident_entry catalog_entries[65] = {\n'+',\n'.join('{&technical_songs[%d],&technical_assets[%d],r%d_source_lfo,&measured_source_tables}'%(j,j,i)for j,i in enumerate([9]if args.compact9 else range(65)))+'\n};\n'
identity=suite.sha((CID+json.dumps(cert,sort_keys=True)+str(args.run_id)+str(args.compact9)).encode());assets+='const uint8_t catalog_build_id[32]={'+','.join(str(x)for x in bytes.fromhex(identity))+'};\n'
refused={10,18,23,32,35,40,41,45,46,49,52,53,54,62};assets+='const uint8_t catalog_vab_admitted[65]={'+','.join(str(int(i not in refused))for i in range(65))+'};\n'
(out/'assets.c').write_text(section(assets));streams=(G/'streams.original-duration.S').read_text()
if args.compact9:streams=compact.compact_streams(streams)
(out/'streams.S').write_text(streams.replace('.section .rodata.source_streams,"a",@progbits','.section srconst,"a",@progbits'))
sources=[]
for src in suite.SOURCES:
 if src.name in ('common_player_v2.c',):src=N/'src'/src.name
 elif src.name=='srwf_layer_native.c':src=N/'src'/src.name
 elif src.name=='srwf_native_voice.c':src=P/'src/native_voice_fade.c'
 elif src.name=='layer_strict.c':src=P/'src/layer_strict.c'
 sources.append(src)
sources += [suite.D/'srwf_freestanding.c',P/'src/common_runtime.c',P/'src/common_entry.c']+list(sorted((N/'src').glob('*.S')))+[P/'src'/n for n in ['rr0_natural.c','rr0_native_adapter.c','rr0_native_wrappers.c','rr0_native_wrappers.S','rr0_resident_glue.c','rr0_vab_api.S','rr0_keyon_seen.S']]+[P/'generation-guard/rr0_bank_generations.c',P/'run-domain/rr0_run_domain.c',G/'record9_capability.c',out/'assets.c',out/'streams.S']
for i in ([9]if args.compact9 else range(65)):
 p=out/f'profile-{i}.c';p.write_text(section((G/'profile.c'if i==9 else canonical/f'cache/record-{i}/profile.c').read_text()));sources.append(p)
ld=out/'resident.ld';ld.write_text('''ENTRY(srwf_psf_init)
SECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) }
 . = ALIGN(16); __start_srconst = .; srconst : { *(srconst) } __stop_srconst = .;
 .data : { *(.data*) } .got : { *(.got*) } . = ALIGN(16); __bss_start = .;
 .bss : { *(.bss*) *(COMMON) } . = ALIGN(16); __bss_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) }
 ASSERT(__bss_end <= 0x80600000, "resident exceeds 4MiB expansion contract") }
''')
sources=[Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/stop-failure-02/quiet-fix/src/rr0_native_adapter.c') if src.name=='rr0_native_adapter.c' else Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/stop-failure-02/quiet-fix/generation-guard/rr0_bank_generations.c') if src.name=='rr0_bank_generations.c' else src for src in sources]
sources+=[Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/final/src/rr0_main_pump.c'),Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/main-pump-03/queue-gate/src/rr0_main_pump.S')]
env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(out/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(out/'cache-local'));inc=sum([['-I',str(x)]for x in [Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/stop-failure-02/quiet-fix/src'),Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/stop-failure-02/quiet-fix/generation-guard'),P/'src',P/'run-domain',P/'generation-guard',G,N/'src',*suite.INCLUDES]],[]);objects=[out/f'{i}-{s.stem}.o'for i,s in enumerate(sources)]
def compile(pair):
 src,obj=pair;subprocess.run([str(z),'cc',*FLAGS,'-DSRWF_RR0_DIAGNOSTIC=1',f'-DSRWF_RR0_RUN_ID={args.run_id}u',*inc,'-c',str(src),'-o',str(obj)],env=env,check=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:list(pool.map(compile,zip(sources,objects)))
elf=out/'resident.elf';subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],env=env,check=True);assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
sy={f[2]:int(f[0],16)for l in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(f:=l.split())==3}
data=elf.read_bytes();shoff=struct.unpack_from('<I',data,32)[0];ents,n,strings=struct.unpack_from('<HHH',data,46);rows=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)];nr=rows[strings];names=data[nr[4]:nr[4]+nr[5]];sections={names[r[0]:].split(b'\0')[0].decode():r for r in rows};alloc=[r for r in rows if r[2]&2 and r[5]];base=min(r[3]for r in alloc);end=max(r[3]+r[5]for r in alloc);assert base==0x80200000 and end<=0x80600000
image=bytearray((end-base+2047)&~2047)
for r in alloc:
 if r[1]==1:image[r[3]-base:r[3]-base+r[5]]=data[r[4]:r[4]+r[5]]
 else:assert r[1]==8
(out/'FCORE.BIN').write_bytes(image)
original=(F/'mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();assert suite.sha(original)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d';word=lambda a:struct.unpack_from('<I',original,2048+a-0x80010000)[0]
hooks=[]
for a,name,target in [(0x800fa9bc,'rra_native_flush_wrapper',0x800fdcc8),(0x800fe088,'rra_native_emit_wrapper',0x800fe478),(0x800fe0a8,'rra_native_emit_wrapper',0x800fe478)]+[(a,'srwf_psf_vab_close',0x80101738)for a in [0x800541b8,0x800545f4,0x800548e8,0x800549c8,0x80054dfc,0x800556f0,0x80055fc4]]+[(a,'srwf_psf_vab_open',0x80101b38)for a in [0x80054690,0x8005535c]]:
 pre=0xc000000|((target>>2)&0x3ffffff);assert word(a)==pre;hooks.append(dict(address=a,preimage=pre,delay=word(a+4),symbol=name,replacement=0xc000000|((sy[name]>>2)&0x3ffffff)))
# Post-native KeyOn tap: all main-image allocator calls target0x800FF238 from
#0x800FECA0; successful masks leave the shared epilogue after record metadata.
assert word(0x800fef70)==0x02401021 and word(0x800fef74)==0x8fbf0144
hooks.extend([dict(address=0x800fef70,preimage=word(0x800fef70),symbol='srwf_rr0_keyon_exit',replacement=0x08000000|((sy['srwf_rr0_keyon_exit']>>2)&0x3ffffff)),dict(address=0x800fef74,preimage=word(0x800fef74),symbol='displaced_return_load',replacement=0)])
assert word(0x80054308)==0x27bdffe8 and word(0x8005430c)==0x3c028014
hooks.extend([dict(address=0x80054308,preimage=word(0x80054308),symbol='rmp_native_main_wrapper',replacement=0x08000000|((sy['rmp_native_main_wrapper']>>2)&0x3ffffff)),dict(address=0x8005430c,preimage=word(0x8005430c),symbol='displaced_main_prologue',replacement=0)])
r=dict(status='LINKED_ISOLATED_FULL65_DIAGNOSTIC_NOT_EXECUTION_VERIFIED',candidate_identity=identity,basis_identity=CID,descriptor_records=([9]if args.compact9 else list(range(65))),capability=cert['capability'],diagnostic_run_id=args.run_id,resident_bytes=len(image),resident_sha256=suite.sha(image),elf_sha256=suite.sha(data),symbols=sy,code_ranges=[[sections['.text'][3],sections['.text'][3]+sections['.text'][5]]],zero_ranges=[[sy['__bss_start'],sy['__bss_end']]],immutable_bytes=sy['__stop_srconst']-sy['__start_srconst'],new_scalar_hooks=hooks,source_sha256={str(s.relative_to(ROOT)):suite.sha(s.read_bytes())for s in sources},changed_glue_opcode_scan=[opcode_scan(o)for s,o in zip(sources,objects)if P in s.parents],vab_admitted_records=[i for i in range(65)if i not in refused],vab_refused_records=sorted(refused),limits=['NO media/archive/loader/GUI emission or production adoption','Full65 descriptors retain14 canonical VABrefusals; onlyrecord9 originalduration capability changes','Runprofile explicit launchattestation: originalF+BIOS,pinnedcore,CPU100/8MiB,title/menu audition,normalwriters assumption','Native sequenceClose may precede SPUquiet; actualVABfreeguard retains oldallocation until exactquiet','No runtimeWCET/audio acceptance'])
(out/'build.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k not in ('symbols','source_sha256','new_scalar_hooks','changed_glue_opcode_scan')},indent=2))
