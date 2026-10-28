#!/usr/bin/env python3
"""F-specific exact-sector plan/writer. Original disc is read-only.
Only selected BGM entry, SYSTEM.CNF, root records, and proven zero tail sectors
may differ; CD-DA, original EXE and final parity-exception sector remain intact.
"""
import hashlib,json,struct,argparse,os
from pathlib import Path
import xa_sector as xa
SHA='4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25'
RAW=2352;DATA=2048;FREE=(214264,214413);TOTAL=228064

def sha(b):return hashlib.sha256(b).hexdigest()
def bi(n):return struct.pack('<I',n)+struct.pack('>I',n)
def both(b,o):
 a=struct.unpack_from('<I',b,o)[0];z=struct.unpack_from('>I',b,o+4)[0]
 if a!=z:raise ValueError('dual endian')
 return a

def records(data):
 p=0;out=[]
 while p<len(data)and data[p]:
  n=data[p]
  if n<34 or p+n>2048:raise ValueError('root record boundary')
  r=bytes(data[p:p+n]);name=r[33:33+r[32]];out.append((p,r,name));p+=n
 if any(data[p:]):raise ValueError('root padding')
 return out,p

def new_record(template,name,lba,size):
 n=template[32];suffix=template[33+n+(not n%2):];r=bytearray(template[:33]+name+(b'\0'if not len(name)%2 else b'')+suffix);r[0]=len(r);r[32]=len(name);r[2:10]=bi(lba);r[10:18]=bi(size);return bytes(r)

def plan(original,archive,wrapper,core):
 if len(original)!=TOTAL*RAW or sha(original)!=SHA:raise ValueError('exact original disc')
 def sec(l):return original[l*RAW:(l+1)*RAW]
 pvd=xa.validate_sector(sec(16),16)
 if pvd[40:72].rstrip()!=b'SLPS_01727' or both(pvd,80)!=TOTAL or both(pvd,158)!=22 or both(pvd,166)!=2048:raise ValueError('F geometry')
 root=bytearray(xa.validate_sector(sec(22),22));rows,used=records(root);by={n:(p,r)for p,r,n in rows}
 if b'SRWFMOD.EXE;1'in by or b'FCORE.BIN;1'in by:raise ValueError('existing resident names')
 owners=[]
 for _,r,n in rows:
  if n in [b'\0',b'\1']:continue
  lo=both(r,2);end=lo+(both(r,10)+2047)//2048;owners.append((lo,end))
 if any(lo<FREE[1]and FREE[0]<hi for lo,hi in owners):raise ValueError('tail has an owner')
 for l in range(*FREE):
  s=sec(l)
  if s[:12]!=xa.SYNC or s[12:15]!=xa.address(l)or s[15]!=2 or s[16:24]!=bytes(8)or any(s[24:2072])or xa.regenerated(s)!=s:raise ValueError('tail not verified blank')
 patch={}
 def put(l,data,new=False,last=False):
  if len(data)!=DATA:raise ValueError('payload sector size')
  s=bytearray(sec(l))
  if new:s[16:24]=bytes([0,0,0x89 if last else 8,0])*2
  else:xa.validate_sector(s,l)
  s[24:2072]=data;s=xa.regenerated(s);xa.validate_sector(s,l);patch[l]=s
 for name,payload in [(b'BGM.BIN;1',archive)]:
  _,r=by[name];lo=both(r,2);size=both(r,10)
  if len(payload)!=size:raise ValueError('archive extent must stay fixed')
  for i in range((size+2047)//2048):
   data=bytearray(sec(lo+i)[24:2072]);chunk=payload[i*2048:(i+1)*2048];data[:len(chunk)]=chunk
   if data!=sec(lo+i)[24:2072]:put(lo+i,bytes(data))
 _,tr=by[b'SLPS_017.27;1'];next_lba=FREE[0];added=[]
 for name,payload in [(b'SRWFMOD.EXE;1',wrapper),(b'FCORE.BIN;1',core)]:
  count=(len(payload)+2047)//2048
  if next_lba+count>FREE[1]:raise ValueError('tail capacity')
  for i in range(count):put(next_lba+i,payload[i*2048:(i+1)*2048].ljust(2048,b'\0'),True,i==count-1)
  r=new_record(tr,name,next_lba,len(payload))
  if used+len(r)>2048:raise ValueError('root capacity')
  root[used:used+len(r)]=r;used+=len(r);added.append({'name':name.decode(),'lba':next_lba,'bytes':len(payload),'sha256':sha(payload)});next_lba+=count
 pos,r=by[b'SYSTEM.CNF;1'];lo=both(r,2);size=both(r,10);data=bytearray(xa.validate_sector(sec(lo),lo));old=data[:size];new=old.replace(b'SLPS_017.27;1',b'SRWFMOD.EXE;1')
 if old==new:raise ValueError('boot text')
 data[:size]=new.ljust(size,b'\0');put(lo,bytes(data));root[pos+10:pos+18]=bi(len(new));put(22,bytes(root))
 report={'source_sha256':SHA,'archive_sha256':sha(archive),'added':added,'changed_sectors':sorted(patch),'unchanged_original_exe':True,'unchanged_audio_from_lba':214414,'preserved_final_gap_sector':214413,'status':'sector plan, not runtime validation'}
 return patch,report

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--resident',type=Path,default=Path('private/resident_candidate'));a=p.parse_args();root=Path('private');source=root/'inputs/ps-f/disc.bin';original=source.read_bytes();patch,r=plan(original,a.archive.read_bytes(),(a.resident/'SRWFMOD.EXE').read_bytes(),(a.resident/'FCORE.BIN').read_bytes())
 with a.out.open('xb')as f:
  for l in range(TOTAL):f.write(patch.get(l,original[l*RAW:(l+1)*RAW]))
 # Full exact reread, not only the intended patch buffers.
 h=hashlib.sha256()
 with a.out.open('rb')as f:
  for l in range(TOTAL):
   s=f.read(RAW);expected=patch.get(l,original[l*RAW:(l+1)*RAW])
   if s!=expected:raise ValueError('saved sector mismatch')
   h.update(s)
 r['output_sha256']=h.hexdigest();r['output_bytes']=TOTAL*RAW;a.out.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
