from pathlib import Path
import sys,json,hashlib
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'));import xa_sector as xa
from psf_trial_media import records,both
p=ROOT/'srwf-recovery/private/timer-record0-fade-candidate/candidate';b=(p/'SRWF_record0_fade.bin').read_bytes();rs,_=records(xa.validate_sector(b[22*2352:23*2352],22));rows=[]
for name in ['FCORE.BIN','SRWFMOD.EXE','BGM.BIN']:
 r=next(r for _,r,n in rs if n==(name+';1').encode());lba,size=both(r,2),both(r,10);data=b''.join(xa.validate_sector(b[i*2352:(i+1)*2352],i)for i in range(lba,lba+(size+2047)//2048))[:size];assert data==(p/name).read_bytes();rows.append({'name':name,'bytes':size,'sha256':hashlib.sha256(data).hexdigest(),'exact':True})
r={'disc_sha256':hashlib.sha256(b).hexdigest(),'payloads':rows,'runtime_verified':False};(p.parent/'media-readback.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
