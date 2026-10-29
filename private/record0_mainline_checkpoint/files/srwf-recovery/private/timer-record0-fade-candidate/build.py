"""Separate route-only resident; immutable v007 assets and native patch sites."""
from pathlib import Path
import os,sys,json,struct,subprocess,hashlib
ROOT=Path.cwd();P=ROOT/'srwf-recovery/private/timer-record0-fade-candidate';B=ROOT/'srwf-recovery/private/rebuild-baseline';R=ROOT/'srwf-recovery/private/timer-song-route';D=ROOT/'srwf-code-recovery/driver';Z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from build_psf_resident import elf_image
from psf_resident_loader import make_contract,generate
assert hashlib.sha256((B/'v007/FCORE.BIN').read_bytes()).hexdigest()=='0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1'
old=json.loads((B/'v007/build.json').read_text());O=P/'obj';O.mkdir(exist_ok=True);env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(P/'zig-cache'))
flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-I'+str(B/'driver'),'-I'+str(D),'-I'+str(R)]
names=['srwf_native_voice','srwf_owned_voice','srwf_voice_lease','srwf_voice_shadow','srwf_stream_player','srwf_score_stream','srwf_freestanding']
L=ROOT/'srwf-recovery/private/timer-layer-player-workspace';T=ROOT/'srwf-recovery/private/timer-layer-runtime-adapter';S=ROOT/'srwf-recovery/private/timer-layer-strict-policy'
flags+=['-I'+str(L),'-I'+str(T),'-I'+str(S)]
sources=[(P/'srwf_native_voice_fade.c') if n=='srwf_native_voice' else B/'driver'/(n+'.c')for n in names]+[P/'srwf_psf_entry_record0.c',R/'song_route.c']+[D/(n+'.c')for n in ['srwf_layer_stream','srwf_layer_profile','srwf_layer_profile_native','srwf_layer_native','srwf_release_tail','srwf_source_tempo','srwf_layer_clock']]+[L/'layer_player.c',T/'layer_runtime.c',S/'layer_strict.c']+[B/'driver'/(n+'.S')for n in ['srwf_native_tick_tail','srwf_native_alloc_exit','srwf_psf_critical']]+[P/'play_gp_shim.S']+[P/'record0_assets.c',P.parent/'ss-recovered/layer-0/profile.c']
objects=[]
for s in sources:
 o=O/(s.stem+'.o');subprocess.run([str(Z),'cc',*flags,*(['-mno-check-zero-division'] if s.name=='srwf_source_tempo.c' else []),*(['-Dsrwf_native_tick_dispatch=srwf_layer_tick_dispatch'] if s.name=='layer_runtime.c' else []),'-c',str(s),'-o',str(o)],env=env,check=True);objects.append(str(o))
elf=P/'resident.elf';subprocess.run([str(Z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(B/'driver/link/resident.ld'),*objects,'-o',str(elf)],env=env,check=True)
assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
symbols={s.split()[2]:int(s.split()[0],16)for s in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(s.split())==3}
image,sections=elf_image(elf.read_bytes());oldimg=(B/'v007/FCORE.BIN').read_bytes()
# Each accepted table and score payload must be identical at its new address.
lengths={} # new explicitly bounded record0 assets; legacy tables not linked
# Preserve native preimages and every patch site; relocate only old resident targets.
patches=[];moves=[]
for pc,pre,w in old['contract']['patches']:
 if pc==0x800671b0:continue # loader owns SetMem8 patch
 new=w;dest=(pc&0xf0000000)|((w&0x3ffffff)<<2)
 if w>>26 in (2,3) and 0x80200000<=dest<0x80220000:
  names=[n for n,a in old['symbols'].items()if a==dest];assert len(names)==1,(hex(dest),names);name=names[0];new=(w&0xfc000000)|((symbols[name]>>2)&0x3ffffff);moves.append([hex(pc),name,hex(dest),hex(symbols[name])])
 
 if pc==0x80110040:
  index=json.loads((P/'archive-report.json').read_text())['index_patch'];assert index[0]==pc and index[1]==pre;new=index[2]
 patches.append([pc,pre,new])
t=sections['.text'];
for a in range(t[3],t[3]+t[5],4):
 w=struct.unpack_from('<I',image,a-0x80200000)[0]
 assert not(w>>26==0 and w&63 in (48,49,50,51,52,54)),('MIPS-II trap',hex(a))
target=(ROOT/'srwf-recovery/private/v006/files/SLPS_017.27').read_bytes();c=make_contract(target,image,patches,init_entry=symbols['srwf_psf_init'],code_ranges=[(t[3],t[3]+t[5])],zero_ranges=[(symbols['__bss_start'],symbols['__bss_end'])]);assert len(c['patches'])==21
out=P/'candidate';out.mkdir(exist_ok=True);g=generate(c);(out/'FCORE.BIN').write_bytes(image);(out/'SRWFMOD.EXE').write_bytes(g['exe']);(out/'build.json').write_text(json.dumps({'contract':c,'symbols':symbols,'record0_temporary_cue':True,'native_hook_sites_preserved':True,'relocations':moves},indent=2)+'\n')
r={'resident_sha256':hashlib.sha256(image).hexdigest(),'loader_sha256':hashlib.sha256(g['exe']).hexdigest(),'resident_bytes':len(image),'patch_count':len(c['patches']),'preserved_table_sizes':lengths,'source_sha256':{str(s.relative_to(ROOT)):hashlib.sha256(s.read_bytes()).hexdigest()for s in sources},'runtime_verified':False,'native_hook_sites_preserved':True};(P/'build-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k!='source_sha256'}))
