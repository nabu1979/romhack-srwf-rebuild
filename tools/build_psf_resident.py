#!/usr/bin/env python3
"""Build private resident and authenticated bootstrap, not a patched disc.
Requires the user's approved8MiB premise; original files remain read-only.
"""
import argparse,json,os,struct,subprocess,hashlib
from pathlib import Path
from psf_resident_loader import make_contract,generate
from psf_trial_archive import embedded_index_patch

def elf_image(data):
 if data[:7]!=b'\x7fELF\x01\x01\x01':raise ValueError('ELF32LE required')
 shoff=struct.unpack_from('<I',data,32)[0];ents,n,strings=struct.unpack_from('<HHH',data,46)
 rows=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)]
 sr=rows[strings];names=data[sr[4]:sr[4]+sr[5]];sections={}
 for r in rows:
  name=names[r[0]:].split(b'\0')[0].decode();sections[name]=r
 alloc=[r for r in rows if r[2]&2 and r[5]];base=min(r[3]for r in alloc);end=max(r[3]+r[5]for r in alloc)
 if base!=0x80200000 or end>base+0x20000:raise ValueError('resident range')
 out=bytearray((end-base+2047)&~2047)
 for r in alloc:
  if r[1]==1:out[r[3]-base:r[3]-base+r[5]]=data[r[4]:r[4]+r[5]]
  elif r[1]!=8:raise ValueError('unsupported allocated section')
 return bytes(out),sections

def main():
 a=argparse.ArgumentParser();a.add_argument('--zig',required=True);a.add_argument('--archive',type=Path,required=True);a.add_argument('--entry',type=int,default=45);a.add_argument('--out',type=Path,default=Path('private/resident_candidate'));a=a.parse_args();root=Path.cwd();out=a.out.resolve();out.mkdir(exist_ok=True)
 env=dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(root/'private/zig-cache'),ZIG_GLOBAL_CACHE_DIR=str(root/'private/zig-global-cache'))
 flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Idriver']
 score=(root/'private/native_trial_data/score.sfsc').read_bytes();src=out/'score.c';src.write_text('const unsigned char srwf_resident_score[]={'+','.join(map(str,score))+'};\nconst unsigned srwf_resident_score_size='+str(len(score))+';\n')
 sources=[Path('driver/'+n+'.c')for n in ['srwf_trial_player','srwf_native_voice','srwf_owned_voice','srwf_voice_lease','srwf_voice_shadow','srwf_stream_player','srwf_score_stream','srwf_freestanding','srwf_psf_entry']]+[Path('driver/'+n+'.S')for n in ['srwf_native_tick_tail','srwf_native_alloc_exit','srwf_psf_critical']]+[Path('private/native_trial_data/srwf_trial_data.c'),src]
 objects=[]
 for p in sources:
  q=out/(p.stem+'.o');subprocess.run([a.zig,'cc',*flags,'-c',str(p),'-o',str(q)],env=env,check=True);objects.append(str(q))
 elf=out/'resident.elf';subprocess.run([a.zig,'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,driver/link/resident.ld',*objects,'-o',str(elf)],env=env,check=True)
 if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('unresolved symbols')
 symbols={s.split()[2]:int(s.split()[0],16)for s in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()if len(s.split())==3}
 image,sections=elf_image(elf.read_bytes());target=(root/'private/inputs/ps-f/files/SLPS_017.27').read_bytes();patches=[]
 def patch(addr,dest,link):
  old=struct.unpack_from('<I',target,addr-0x80010000+0x800)[0];new=(0x0c000000 if link else 0x08000000)|((symbols[dest]>>2)&0x3ffffff);patches.append((addr,old,new))
 for addr,dest in [(0x80054b2c,'srwf_psf_play'),(0x80054afc,'srwf_psf_all_key_off'),(0x80054cc0,'srwf_psf_pause'),(0x80054ca8,'srwf_psf_resume')]+[(x,'srwf_psf_volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'srwf_psf_stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'srwf_psf_close')for x in [0x8005419c,0x800545d8,0x80054de0]]:patch(addr,dest,True)
 for addr,dest in [(0x800fabb0,'srwf_native_tick_tail'),(0x800ff4c0,'srwf_native_alloc_exit')]:
  patch(addr,dest,False);patches.append((addr+4,struct.unpack_from('<I',target,addr+4-0x80010000+0x800)[0],0))
 patches.append(embedded_index_patch(target,(root/'private/inputs/ps-f/files/BGM.BIN').read_bytes(),a.archive.read_bytes(),entry=a.entry))
 t=sections['.text'];c=make_contract(target,image,patches,init_entry=symbols['srwf_psf_init'],code_ranges=[(t[3],t[3]+t[5])],zero_ranges=[(symbols['__bss_start'],symbols['__bss_end'])])
 g=generate(c);wrapper=g['exe'];(out/'FCORE.BIN').write_bytes(image);(out/'SRWFMOD.EXE').write_bytes(wrapper)
 report={'status':'private candidate only; not installed or game-tested','contract':c,'symbols':symbols,'wrapper_sha256':hashlib.sha256(wrapper).hexdigest(),'wrapper_bytes':len(wrapper)};(out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'image_bytes':len(image),'wrapper_bytes':len(wrapper),'patches':len(c['patches']),'status':report['status']}))
if __name__=='__main__':main()
