"""Hash-bound fresh source restore; never downloads, builds or supplies game data."""
from pathlib import Path
import argparse,hashlib,json,re

def sha(b):return hashlib.sha256(b).hexdigest()
def rel(s):
 p=Path(s)
 if p.is_absolute()or '..'in p.parts:raise ValueError('unsafe path')
 return p

def checked(root,name,row):
 p=root/rel(name)
 if p.is_symlink()or root not in p.resolve().parents:raise ValueError('unsafe source')
 b=p.read_bytes()
 if len(b)!=row['bytes']or sha(b)!=row['sha256']:raise ValueError('identity mismatch '+name)
 return b

def apply_diff(raw,patch):
 old=raw.decode().splitlines(True);ls=patch.decode().splitlines(True);out=[];pos=0;i=0
 while i<len(ls):
  line=ls[i]
  if not line.startswith('@@ '):
   if line.startswith(('--- ','+++ ')):i+=1;continue
   raise ValueError('unexpected patch metadata')
  m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',line)
  if not m:raise ValueError('hunk header')
  start=int(m[1]);count=int(m[2] or 1);at=start-1 if count else start
  if at<pos:raise ValueError('overlapping hunks')
  out.extend(old[pos:at]);pos=at;i+=1;consumed=produced=0
  while i<len(ls)and not ls[i].startswith('@@ '):
   line=ls[i];kind=line[0];body=line[1:]
   if kind in ' -':
    if pos>=len(old)or old[pos]!=body:raise ValueError('patch context mismatch')
    pos+=1;consumed+=1
   if kind in ' +':out.append(body);produced+=1
   if kind not in ' +-':raise ValueError('unsupported patch marker')
   i+=1
  if consumed!=count or produced!=int(m[4] or 1):raise ValueError('hunk length')
 out.extend(old[pos:]);return ''.join(out).encode()

def main():
 a=argparse.ArgumentParser();a.add_argument('--bundle',type=Path,required=True);a.add_argument('--manifest-sha256',required=True);a.add_argument('--base-workspace',type=Path,required=True);a.add_argument('--repository',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a=a.parse_args()
 b=a.bundle.resolve();base=a.base_workspace.resolve();repo=a.repository.resolve();out=a.out.resolve()
 if out.exists():raise ValueError('fresh destination required')
 raw=(b/'CHECKPOINT_MANIFEST.json').read_bytes()
 if sha(raw)!=a.manifest_sha256:raise ValueError('manifest identity')
 m=json.loads(raw)
 for x in m['files']:checked(b,x['path'],x)
 deps=json.loads((b/'BASE_SOURCE_REFERENCES.json').read_text());data={}
 for x in deps['files']:data[x['restore_path']]=checked(base,x['restore_path'],x)
 for x in deps['extra_published_references']:
  v=checked(repo,x['repository_path'],x)
  if hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()!=x['git_blob_sha1']:raise ValueError('published blob identity')
  data[x['restore_path']]=v
 for x in m['files']:
  if 'restore_path'in x:
   if x['restore_path']in data:raise ValueError('overlay collision')
   data[x['restore_path']]=checked(b,x['path'],x)
 t=json.loads((b/'SOURCE_TRANSFORMS.json').read_text());pending=t['aliases']+t['transforms']
 while pending:
  progress=False
  for x in pending[:]:
   if x['base']not in data:continue
   v=data[x['base']]
   if 'patch_path'in x:
    if sha(v)!=x['base_sha256']:raise ValueError('diff base identity')
    v=apply_diff(v,(b/rel(x['patch_path'])).read_bytes())
   if len(v)!=x['bytes']or sha(v)!=x['sha256']:raise ValueError('reconstructed identity '+x['restore_path'])
   if x['restore_path']in data:raise ValueError('transform collision')
   data[x['restore_path']]=v;pending.remove(x);progress=True
  if not progress:raise ValueError('unresolved source transform dependency')
 for name,v in data.items():
  p=out/rel(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 for name,v in data.items():assert(out/name).read_bytes()==v
 receipt={'status':'PASS_FRESH_SOURCE_ONLY_RESTORE','manifest_sha256':sha(raw),'restored_paths':len(data),'originals_audio_media_supplied':False,'runtime_quality_claim':False}
 (out/'RESTORE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
