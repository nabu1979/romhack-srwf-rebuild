#!/usr/bin/env python3
"""Build private Final diagnostic media with optional BGM archive; preserve CDDA."""
if not __debug__: raise RuntimeError("Verification requires normal Python")
from pathlib import Path
import sys,struct,json,hashlib,mmap,argparse
p=argparse.ArgumentParser(description=__doc__)
for k in ('workspace','private'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument("--archive",type=Path)
p.add_argument("--boot-name",default="boot01")
p.add_argument("--media-name",default="media-boot01")
p.add_argument("--legacy-shared-serial",action="store_true",help="reproduce historical media only; default gives Final its own boot identity")
a=p.parse_args()
boot_name=b'SRWFMOD.EXE' if a.legacy_shared_serial else b'SRWFFMOD.EXE'
sys.path.insert(0,str(a.workspace/'srwf-code-recovery/tools'));import xa_sector as xa
from psf_trial_media import records,new_record,bi,both
b=a.private
if 'private' not in b.parts:raise ValueError('private workspace required')
out=b/a.media_name;out.mkdir();boot=b/a.boot_name;core=(boot/'FCORE.BIN').read_bytes();wrapper=(boot/'SRWFMOD.EXE').read_bytes();cut=223500;n=(len(core)+2047)//2048+(len(wrapper)+2047)//2048;core_lba=cut;wrap_lba=cut+(len(core)+2047)//2048
payloads=[(core_lba,core),(wrap_lba,wrapper)]
archive=None
if a.archive:
 archive=a.archive.read_bytes();bgm_lba=cut+n;n+=(len(archive)+2047)//2048;payloads.append((bgm_lba,archive))
 assert hashlib.sha256(archive).hexdigest()==json.loads((boot/'build.json').read_text())['archive_sha256']
assert hashlib.sha256(core).hexdigest()==json.loads((boot/'build.json').read_text())['core_sha256']
assert hashlib.sha256(wrapper).hexdigest()==json.loads((boot/'build.json').read_text())['wrapper_sha256']
with (b/'input/ps.bin').open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as raw:
 assert hashlib.sha256(raw).hexdigest()=='1bc6719328bee1e60b0b477edf6535a6a936e068ebb0007f90f21b4c64057a3e'
 root=xa.validate_sector(raw[22*2352:23*2352],22);rs,_=records(root);changed=[];cnf_lba=None
 for _,r,name in rs:
  r=bytearray(r)
  if name==b'SYSTEM.CNF;1':cnf_lba=both(r,2);cnf=bytes(xa.validate_sector(raw[cnf_lba*2352:(cnf_lba+1)*2352],cnf_lba)[:both(r,10)]).replace(b'SLPS_019.24',boot_name);r[10:18]=bi(len(cnf))
  if name==b'NULL.DA;1':assert both(r,2)==223650;r[2:10]=bi(223650+n)
  elif name not in (b'\0',b'\1'):assert both(r,2)+(both(r,10)+2047)//2048<=cut
  if name==b'F_BGM.BIN;1' and archive is not None:r[2:10]=bi(bgm_lba);r[10:18]=bi(len(archive))
  changed.append(bytes(r))
 template=next(r for _,r,name in rs if name==b'SLPS_019.24;1')
 changed += [new_record(template,b'FCORE.BIN;1',core_lba,len(core)),new_record(template,boot_name+b';1',wrap_lba,len(wrapper))]
 newroot=b''.join(changed);assert len(newroot)<=2048
 def sector(lba,data,sub=8):
  s=bytearray(2352);s[:12]=xa.SYNC;s[12:15]=xa.address(lba);s[15]=2;s[16:20]=s[20:24]=bytes([0,0,sub,0]);s[24:2072]=data.ljust(2048,b'\0');return xa.regenerated(s)
 pvd=bytearray(xa.validate_sector(raw[16*2352:17*2352],16));assert pvd[40:72].strip()==b'SLPS_01924';pvd[80:88]=bi(both(pvd,80)+n)
 patches={16:sector(16,pvd,9),22:sector(22,newroot,0x89),cnf_lba:sector(cnf_lba,cnf,0x89)}
 path=out/'FINAL_BOOT01.bin'
 with path.open('wb')as dest:
  for lba in range(cut):dest.write(patches.get(lba,raw[lba*2352:(lba+1)*2352]))
  for start,data in payloads:
   for i in range((len(data)+2047)//2048):dest.write(sector(start+i,data[i*2048:(i+1)*2048],0x89 if i==(len(data)+2047)//2048-1 else 8))
  dest.write(raw[cut*2352:])
 def msf(x):return f'{x//4500:02}:{x//75%60:02}:{x%75:02}'
 (out/'FINAL_BOOT01.cue').write_text(f'FILE "FINAL_BOOT01.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n TRACK 02 AUDIO\n INDEX 00 {msf(cut+n)}\n INDEX 01 {msf(cut+n+150)}\n')
 with path.open('rb')as f2,mmap.mmap(f2.fileno(),0,access=mmap.ACCESS_READ)as check:
  assert check[(cut+n)*2352:]==raw[cut*2352:]
  for lba in range(cut):assert check[lba*2352:(lba+1)*2352]==patches.get(lba,raw[lba*2352:(lba+1)*2352])
  for start,data in payloads:
   for i in range((len(data)+2047)//2048):
    lba=start+i;actual=xa.validate_sector(check[lba*2352:(lba+1)*2352],lba)
    assert actual==data[i*2048:(i+1)*2048].ljust(2048,b'\0')
  h=hashlib.sha256(check).hexdigest()
 (out/'build.json').write_text(json.dumps(dict(boot_exe_name=boot_name.decode(),expected_emulator_serial=boot_name.decode().replace('.',''),raw_sha256=h,original_sha256=hashlib.sha256(raw).hexdigest(),inserted_sectors=n,original_data_sectors_unchanged_except=sorted(patches),cdda_bytes_preserved=True,audio_adapter_hooks=json.loads((boot/"build.json").read_text()).get("audio_adapter_hooks_enabled",False),custom_bgm_assets=archive is not None),indent=2))
 print(h,n)
