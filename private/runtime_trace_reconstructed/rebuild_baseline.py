import pathlib,shutil,struct,subprocess,os,json,sys
ROOT=pathlib.Path.cwd();SRC=ROOT/'srwf-recovery/code-only-v007/srwf-work';OUT=ROOT/'srwf-recovery/private/rebuild-baseline';OUT.mkdir(exist_ok=True)
shutil.copytree(SRC/'driver',OUT/'driver',dirs_exist_ok=True)
p=OUT/'driver/srwf_voice_shadow.c';p.write_bytes((OUT/'v006_shadow.c').read_bytes())
b=(ROOT/'srwf-recovery/private/v006/files/FCORE.BIN').read_bytes();off=b.index(b'SFSC');size=28+struct.unpack_from('<I',b,off+24)[0];score=b[off:off+size];(OUT/'score.sfsc').write_bytes(score)
(OUT/'score.c').write_text('const unsigned char srwf_resident_score[]={'+','.join(map(str,score))+'};\nconst unsigned srwf_resident_score_size='+str(len(score))+';\n')
arrays=[('struct srwf_trial_region','srwf_trial_regions','[21]'),('struct srwf_trial_keyfit','srwf_trial_keyfits','[125]'),('uint8_t','srwf_trial_vab_program','[12][16]'),('uint8_t','srwf_trial_velocity','[128]'),('uint16_t','srwf_trial_tl_q14','[256]'),('uint8_t','srwf_trial_bend_ranges','[2]'),('uint16_t','srwf_trial_bend_q12','[2][128]')]
(OUT/'srwf_trial_data.c').write_text('#include "srwf_trial_tables.h"\n'+'\n'.join('const '+t+' '+n+sh+'={0};' for t,n,sh in arrays))
zig=str(ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig');env=dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-cache'),ZIG_GLOBAL_CACHE_DIR=str(OUT/'zig-global-cache'))
flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Idriver']
sources=['driver/'+n+'.c' for n in ['srwf_trial_player','srwf_native_voice','srwf_owned_voice','srwf_voice_lease','srwf_voice_shadow','srwf_stream_player','srwf_score_stream','srwf_freestanding','srwf_psf_entry']]+['driver/'+n+'.S' for n in ['srwf_native_tick_tail','srwf_native_alloc_exit','srwf_psf_critical']]+['srwf_trial_data.c','score.c'];objs=[]
for p in sources:
 q=pathlib.Path(p).stem+'.o';subprocess.run([zig,'cc',*flags,'-c',p,'-o',q],env=env,cwd=OUT,check=True);objs.append(q)
subprocess.run([zig,'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,driver/link/resident.ld',*objs,'-o','resident.elf'],cwd=OUT,env=env,check=True)
sys.path.insert(0,str(SRC/'tools'));from build_psf_resident import elf_image
img,sections=elf_image((OUT/'resident.elf').read_bytes());(OUT/'dummy.bin').write_bytes(img)
symbols={s.split()[2]:int(s.split()[0],16)for s in subprocess.check_output(['nm','-n','resident.elf'],cwd=OUT,text=True).splitlines()if len(s.split())==3};(OUT/'symbols.json').write_text(json.dumps(symbols,indent=2))
print('score',hex(off),len(score),'text bytes',sections['.text'][5],'text exact',img[:sections['.text'][5]]==b[:sections['.text'][5]],'rodata',hex(sections['.rodata'][3]))
print({n:hex(symbols[n])for t,n,sh in arrays})
