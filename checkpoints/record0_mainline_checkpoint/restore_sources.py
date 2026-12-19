"""Validate and optionally materialize checkpoint source aliases; never runs builds."""
from pathlib import Path
import argparse,hashlib,json,shutil
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True,help='pinned repository checkout');p.add_argument('--workspace',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
d=json.loads((here/'record0-test-restore-dependencies.json').read_text()); jobs={}
for x in d['source_files']:
 if x.get('base_commit_matching_paths'):
  src=a.base/x['base_commit_matching_paths'][0];data=src.read_bytes();assert sha(data)==x['sha256'],str(src);jobs[x['path']]=data
for src in (here/'files').rglob('*'):
 if src.is_file():jobs[src.relative_to(here/'files').as_posix()]=src.read_bytes()
manifest=json.loads((here/'MANIFEST.json').read_text())
for x in manifest['files']:
 src=here/x['path'];assert sha(src.read_bytes())==x['sha256'],str(src)
for rel,data in jobs.items():
 dst=a.workspace/rel
 if dst.exists():assert dst.read_bytes()==data,'Different existing file; not overwritten: '+str(dst)
for rel,data in jobs.items():
 if a.write:
  dst=a.workspace/rel;dst.parent.mkdir(parents=True,exist_ok=True)
  if not dst.exists():dst.write_bytes(data)
print(('Materialized' if a.write else 'Validated dry run'),len(jobs),'source paths; no builds or game data touched')
