from pathlib import Path
import sys,json,hashlib,struct
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'));import xa_sector as xa
from psf_trial_media import records,both,bi
base=(ROOT/'srwf-recovery/private/v006/raw/disc.bin').read_bytes();assert hashlib.sha256(base).hexdigest()=='ab412f68442feb1f5483ab60a940b4c3669c4b1eb3f37d116bc9fcef3f7cd5f6'
for version,folder in [('record0_fade',ROOT/'srwf-recovery/private/timer-record0-fade-candidate/candidate')]:
 root=bytearray(xa.validate_sector(base[22*2352:23*2352],22));rs,_=records(root);by={n:(p,r) for p,r,n in rs};patch={}
 for name in ['SRWFMOD.EXE','FCORE.BIN','BGM.BIN']:
  payload=(folder/name).read_bytes();pos,r=by[(name+';1').encode()];lba=both(r,2);oldsize=both(r,10);count=(len(payload)+2047)//2048
  assert len(payload)==oldsize or name=='FCORE.BIN' and oldsize<=len(payload)<=0x20000
  assert all(n==(name+';1').encode() or both(rr,2)<=lba or lba+count<=both(rr,2) for pp,rr,n in rs)
  for i in range(count):
   l=lba+i;s=bytearray(base[l*2352:(l+1)*2352])
   if i*2048<oldsize:xa.validate_sector(s,l)
   else:assert s[:12]==xa.SYNC and s[12:15]==xa.address(l) and s[15]==2 and s[16:24]==bytes(8) and xa.regenerated(s)==s
   if i*2048>=oldsize:assert not any(s[24:2072]),'extension is not blank'
   
   if name!='BGM.BIN':s[16:24]=bytes([0,0,0x89 if i==count-1 else 8,0])*2
   chunk=payload[i*2048:(i+1)*2048];s[24:24+len(chunk)]=chunk;
   if name!='BGM.BIN':s[24+len(chunk):2072]=bytes(2048-len(chunk))
   s=xa.regenerated(s);xa.validate_sector(s,l)
   if s!=base[l*2352:(l+1)*2352]:patch[l]=s
  root[pos+10:pos+18]=bi(len(payload))
 s=bytearray(base[22*2352:23*2352]);s[24:2072]=root;s=xa.regenerated(s)
 if s!=base[22*2352:23*2352]:patch[22]=s
 out=folder/('SRWF_'+version+'.bin')
 with out.open('xb') as f:
  for l in range(len(base)//2352):f.write(patch.get(l,base[l*2352:(l+1)*2352]))
 result=out.read_bytes();expected=b''.join(patch.get(l,base[l*2352:(l+1)*2352])for l in range(len(base)//2352));assert result==expected
 sha=hashlib.sha256(result).hexdigest()
 if version=='v007':assert sha=='08f1d612f09923b62d5af3730b1dd7cee7221736db3e3659a67e530786377fb9'
 out.with_suffix('.cue').write_text('FILE "'+out.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
 out.with_suffix('.json').write_text(json.dumps(dict(sha256=sha,bytes=len(result),changed_sectors=sorted(patch),v006_source_verified=True,runtime_verified=False),indent=2))
 print(version,sha,len(patch),'sectors',out)
