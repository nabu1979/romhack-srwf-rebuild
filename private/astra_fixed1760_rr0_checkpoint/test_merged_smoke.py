"""Validate merged source schemas/identities and focused synthetic host tests."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import subprocess
import sys

def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--bundle', type=Path, default=Path(__file__).resolve().parent)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); root = a.workspace.resolve(); bundle = a.bundle.resolve()
    m = json.loads((bundle/'CHECKPOINT_MANIFEST.json').read_text())
    paths = set()
    for row in m['files']:
        assert set(row) <= {'path','bytes','sha256','restore_path'}
        q = Path(row['path']); assert not q.is_absolute() and '..' not in q.parts
        assert row['path'] not in paths; paths.add(row['path'])
        raw = (bundle/q).read_bytes(); assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
        if 'restore_path' in row: assert (root/row['restore_path']).read_bytes()==raw
    transforms = json.loads((bundle/'SOURCE_TRANSFORMS.json').read_text())
    targets = set()
    for row in transforms['aliases']+transforms['transforms']:
        assert row['restore_path'] not in targets; targets.add(row['restore_path'])
        raw = (root/row['restore_path']).read_bytes()
        assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
    inv = json.loads((bundle/'RR0_SEALED_INVENTORY.json').read_text())
    assert inv['total_allowlisted_files']==273 and inv['total_allowlisted_bytes']==1524091
    base = root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic'
    total=0
    for row in inv['files']:
        raw=(base/row['path']).read_bytes(); assert len(raw)==row['bytes'] and sha(raw)==row['sha256'];total+=len(raw)
    lines=''.join(x['sha256']+'  '+x['path']+'\n'for x in sorted(inv['files'],key=lambda x:x['path']))
    assert sha(lines.encode())==inv['file_set_sha256'] and total==1524091
    pycount=jsoncount=0
    for q in root.rglob('*'):
        if not q.is_file() or '__pycache__' in q.parts:continue
        if q.suffix=='.py':ast.parse(q.read_bytes());pycount+=1
        if q.suffix=='.json':json.loads(q.read_bytes());jsoncount+=1
    runner=bundle/'test_restored_rr0_hosts.py'
    r=subprocess.run([sys.executable,str(runner),'--workspace',str(root),'--out',str(a.out.resolve())],text=True,capture_output=True)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    host=json.loads(r.stdout)
    result=dict(status='PASS_MERGED_RESTORE_SCHEMAS_AND_FOCUSED_HOSTS',manifest_rows=len(m['files']),
                exact_diff_results=len(transforms['transforms']),exact_alias_results=len(transforms['aliases']),
                sealed273_restored_byte_exact=True,python_ast_parsed=pycount,json_parsed=jsoncount,
                host_runs=host['runs'],original_game_bios_audio_supplied=False,
                limits=host['limits']+['Historical MIPS/linked/loader/converter/GUI procedures require excluded private inputs and were not repeated.'])
    (a.out.resolve()/'merged-report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
