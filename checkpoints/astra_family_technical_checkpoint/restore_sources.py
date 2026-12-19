"""Fresh source-only restore from pinned verified base; no media, network or build."""
from pathlib import Path
import argparse,json,hashlib

def sha(b):return hashlib.sha256(b).hexdigest()
def relative(s):
 p=Path(s)
 if p.is_absolute() or '..' in p.parts:raise ValueError('unsafe path')
 return p

def checked(root,name,row):
 p=root/relative(name)
 if p.is_symlink() or root not in p.resolve().parents:raise ValueError('unsafe source')
 b=p.read_bytes()
 if len(b)!=row['bytes'] or sha(b)!=row['sha256']:raise ValueError('identity mismatch '+name)
 return b

def main():
 a=argparse.ArgumentParser();a.add_argument('--bundle',type=Path,required=True);a.add_argument('--manifest-sha256',required=True);a.add_argument('--base-workspace',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a=a.parse_args()
 bundle=a.bundle.resolve();base=a.base_workspace.resolve();out=a.out.resolve()
 if out.exists():raise ValueError('fresh output required')
 raw=(bundle/'CHECKPOINT_MANIFEST.json').read_bytes()
 if sha(raw)!=a.manifest_sha256:raise ValueError('manifest identity mismatch')
 m=json.loads(raw)
 for row in m['files']:checked(bundle,row['path'],row)
 dep=json.loads((bundle/'BASE_SOURCE_REFERENCES.json').read_text());data={}
 for row in dep['files']:data[row['restore_path']]=checked(base,row['restore_path'],row)
 for row in m['files']:
  if 'restore_path'in row:
   name=row['restore_path'];b=checked(bundle,row['path'],row)
   if name in data and data[name]!=b:raise ValueError('conflicting source overlay '+name)
   data[name]=b
 for name,b in data.items():
  p=out/relative(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 for name,b in data.items():assert(out/name).read_bytes()==b
 receipt={'status':'PASS_FRESH_SOURCE_ONLY_RESTORE','files':len(data),'manifest_sha256':sha(raw),'originals_or_binaries_supplied':False,'build_or_gameplay_acceptance':False}
 (out/'RESTORE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
