"""Offline source-only overlay onto checkpoint33-restored workspace. No originals/network."""
from pathlib import Path
import argparse,hashlib,json

def sha(b):return hashlib.sha256(b).hexdigest()
def rel(s):
 p=Path(s)
 if p.is_absolute() or not p.parts or any(x in ('..','.')for x in p.parts):raise ValueError('relative positive path required')
 return p
def checked(root,name,row):
 p=root/rel(name)
 if p.is_symlink() or not p.is_file() or root not in p.resolve().parents:raise ValueError('regular in-root input required')
 b=p.read_bytes()
 if len(b)!=row['bytes'] or sha(b)!=row['sha256']:raise ValueError('input hash mismatch: '+name)
 return b
def main():
 if not __debug__:raise RuntimeError('Assertions required')
 ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True);ap.add_argument('--manifest-sha256',required=True);ap.add_argument('--checkpoint33',type=Path,required=True);ap.add_argument('--repository',type=Path,required=True);ap.add_argument('--workspace',type=Path,required=True);a=ap.parse_args()
 bundle=a.bundle.resolve();cp=a.checkpoint33.resolve();repo=a.repository.resolve();out=a.workspace.resolve()
 raw=(bundle/'CHECKPOINT_MANIFEST.json').read_bytes()
 if sha(raw)!=a.manifest_sha256:raise ValueError('overlay manifest identity')
 m=json.loads(raw);craw=(cp/'CHECKPOINT_MANIFEST.json').read_bytes()
 if sha(craw)!=m['base_checkpoint_manifest_sha256']:raise ValueError('checkpoint33 identity')
 cm=json.loads(craw);base=list(cm['files']);mapping=json.loads(checked(cp,'files/srwf-recovery/private/reconstruction-v5/RESTORE_SOURCE_MAP.json',next(x for x in base if x['restore_path'].endswith('/RESTORE_SOURCE_MAP.json'))));base+=mapping['files']
 # Prove prior source restore complete, not an arbitrary old workspace.
 for row in base:checked(out,row['restore_path'],row)
 rows={};data={}
 for row in m['payload']+m['references']:
  dst=str(rel(row['restore_path']))
  if dst in rows:raise ValueError('duplicate target')
  kind=row['kind']
  if kind=='new_payload':b=checked(bundle,row['path'],row)
  elif kind=='checkpoint33_alias':b=checked(cp,row['checkpoint_path'],row)
  elif kind=='inherited_checkpoint33':b=checked(out,dst,row)
  elif kind=='published_git_blob':
   b=checked(repo,row['repository_path'],row)
   if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=row['git_blob_sha1']:raise ValueError('published blob identity')
  else:raise ValueError('unknown input kind')
  rows[dst]=row;data[dst]=b
 for row in m['aliases']:
  dst=str(rel(row['restore_path']));b=data[row['source_restore_path']]
  if dst in rows or sha(b)!=row['sha256'] or len(b)!=row['bytes']:raise ValueError('invalid alias')
  rows[dst]=row;data[dst]=b
 for dst,b in data.items():
  target=out/dst
  if any(q.is_symlink() for q in [target,*target.parents]if q!=out.parent):raise ValueError('symlink target path')
  if target.exists() and (not target.is_file() or target.read_bytes()!=b):raise ValueError('existing nonidentical source refuses overwrite: '+dst)
 # All identities/collisions verified before any write.
 for dst,b in data.items():
  target=out/dst;target.parent.mkdir(parents=True,exist_ok=True)
  if not target.exists():target.write_bytes(b)
 for dst,row in rows.items():checked(out,dst,row)
 r={'status':'PASS_OFFLINE_SOURCE_OVERLAY_READBACK','base_files_verified':len(base),'overlay_targets':len(data),'manifest_sha256':sha(raw),'private_originals_or_generated_assets_supplied':False,'build_or_emulator_execution_claimed':False}
 (out/'NATIVE_CLOSURE_RESTORE_RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
