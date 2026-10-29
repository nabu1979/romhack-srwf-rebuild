"""Restore the positive source-only checkpoint plus pinned published references.

No network, originals, generated music, binaries, or original cache are supplied.
The caller retains the checkpoint manifest SHA256 as the integrity trust anchor.
"""
if not __debug__:
 raise RuntimeError('Verification requires assertions; Python -O is not supported')
import argparse,hashlib,json
from pathlib import Path

def digest(data):return hashlib.sha256(data).hexdigest()
def relative(value):
 p=Path(value)
 if not value or not p.parts or p.is_absolute() or '..' in p.parts or '.' in p.parts:
  raise ValueError('workspace-relative positive path required')
 return p
def checked_file(root,path,expected):
 p=root/relative(path)
 if p.is_symlink() or not p.is_file() or root not in p.resolve().parents:
  raise ValueError('regular in-root file required: '+str(p))
 data=p.read_bytes()
 if len(data)!=expected['bytes'] or digest(data)!=expected['sha256']:
  raise ValueError('source identity mismatch: '+str(p))
 return data
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--checkpoint',type=Path,required=True)
 ap.add_argument('--manifest-sha256',required=True)
 ap.add_argument('--repository',type=Path,required=True)
 ap.add_argument('--workspace',type=Path,required=True)
 a=ap.parse_args();checkpoint=a.checkpoint.resolve();repo=a.repository.resolve();out=a.workspace.resolve()
 raw=(checkpoint/'CHECKPOINT_MANIFEST.json').read_bytes()
 if digest(raw)!=a.manifest_sha256:raise ValueError('checkpoint manifest identity')
 manifest=json.loads(raw)
 if manifest['schema']!='srwf-f-reconstructed-source-checkpoint-v1':raise ValueError('checkpoint schema')
 if out.exists():raise ValueError('fresh workspace required')
 restored={};payload={}
 for row in manifest['files']:
  dst=str(relative(row['restore_path']))
  if dst in restored:raise ValueError('duplicate payload destination')
  data=checked_file(checkpoint,row['path'],row);restored[dst]=data;payload[dst]=data
 map_path='srwf-recovery/private/reconstruction-v5/RESTORE_SOURCE_MAP.json'
 source_map=json.loads(payload[map_path])
 if source_map['commit']!=manifest['published_dependency_commit']:raise ValueError('reference commit mismatch')
 for row in source_map['files']:
  dst=str(relative(row['restore_path']));data=checked_file(repo,row['repository_path'],row)
  gitsha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  if gitsha!=row['git_blob_sha1']:raise ValueError('reference Git blob identity')
  if dst in restored:raise ValueError('payload/reference destination collision')
  restored[dst]=data
 # All source validation completes before creating the destination workspace.
 out.mkdir(parents=True)
 for path,data in restored.items():
  target=out/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 for path,data in restored.items():
  if (out/path).read_bytes()!=data:raise ValueError('restored readback mismatch')
 report=dict(status='PASS_SOURCE_ONLY_RESTORE',checkpoint_manifest_sha256=digest(raw),
             checkpoint_payload_files=len(payload),published_reference_files=len(source_map['files']),
             restored_files=len(restored),private_originals_supplied=False,
             generated_music_or_binary_supplied=False,unpublished_92_identity_restored=False)
 (out/'RESTORE_RECEIPT.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
