import pathlib,json,struct,subprocess,os,sys,hashlib
ROOT=pathlib.Path.cwd();OUT=ROOT/'srwf-recovery/private/rebuild-baseline';SRC=ROOT/'srwf-recovery/code-only-v007/srwf-work';b=(ROOT/'srwf-recovery/private/v006/files/FCORE.BIN').read_bytes();sym=json.loads((OUT/'symbols.json').read_text())
rows=[('struct srwf_trial_region','srwf_trial_regions','[21]','<4BbBH',21),('struct srwf_trial_keyfit','srwf_trial_keyfits','[125]','<BBHHH',125),('uint8_t','srwf_trial_vab_program','[12][16]','<16B',12),('uint8_t','srwf_trial_velocity','[128]','<B',128),('uint16_t','srwf_trial_tl_q14','[256]','<H',256),('uint8_t','srwf_trial_bend_ranges','[2]','<B',2),('uint16_t','srwf_trial_bend_q12','[2][128]','<128H',2)]
s='#include "srwf_trial_tables.h"\n'
for t,n,sh,fmt,count in rows:
 size=struct.calcsize(fmt);off=sym[n]-0x80200000;rs=[struct.unpack_from(fmt,b,off+i*size)for i in range(count)];v=[str(r[0])if len(r)==1 else '{'+','.join(map(str,r))+'}'for r in rs];s+='const '+t+' '+n+sh+'={'+','.join(v)+'};\n'
(OUT/'srwf_trial_data.c').write_text(s)
zig=str(ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig');env=dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-cache'),ZIG_GLOBAL_CACHE_DIR=str(OUT/'zig-global-cache'));flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Idriver']
objects=[n+'.o'for n in ['srwf_trial_player','srwf_native_voice','srwf_owned_voice','srwf_voice_lease','srwf_voice_shadow','srwf_stream_player','srwf_score_stream','srwf_freestanding','srwf_psf_entry','srwf_native_tick_tail','srwf_native_alloc_exit','srwf_psf_critical','srwf_trial_data','score']]
sys.path.insert(0,str(SRC/'tools'));from build_psf_resident import elf_image
for version in ['v006','v007']:
 if version=='v007':(OUT/'driver/srwf_voice_shadow.c').write_bytes((SRC/'driver/srwf_voice_shadow.c').read_bytes())
 for p in ['srwf_trial_data.c','driver/srwf_voice_shadow.c']:
  subprocess.run([zig,'cc',*flags,'-c',p,'-o',pathlib.Path(p).stem+'.o'],env=env,cwd=OUT,check=True)
 subprocess.run([zig,'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,driver/link/resident.ld',*objects,'-o',version+'.elf'],cwd=OUT,env=env,check=True)
 img,sections=elf_image((OUT/(version+'.elf')).read_bytes());sha=hashlib.sha256(img).hexdigest();expected='eae3ae608af8be25a9eacc98123a0868d35cd75f9965481a8ed3a70142dda6cc' if version=='v006' else '0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1';assert sha==expected,(version,sha,expected)
 (OUT/(version+'-FCORE.BIN')).write_bytes(img)
 symbols={s.split()[2]:int(s.split()[0],16)for s in subprocess.check_output(['nm','-n',version+'.elf'],cwd=OUT,text=True).splitlines()if len(s.split())==3};(OUT/(version+'-symbols.json')).write_text(json.dumps(symbols,indent=2));(OUT/(version+'-sections.json')).write_text(json.dumps(sections));print(version,len(img),sha,'EXACT')
