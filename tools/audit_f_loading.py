#!/usr/bin/env python3
"""Audit exact F42 build sources and synthetic bank-wait recovery; no media changes."""
import argparse, hashlib, json, struct, subprocess, tempfile
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace',type=Path,required=True)
    ap.add_argument('--build',type=Path,required=True)
    args=ap.parse_args()
    root=args.workspace.resolve(); build=args.build.resolve()
    info=json.loads((build/'build.json').read_text())
    for rel, expected in info['source_sha256'].items():
        if sha(root/rel)!=expected: raise ValueError('source mismatch: '+rel)
    if info['resident_sha256']!='6bf1c4176fb92e3836c316dc6425ed635f6a34cf4037325b0cb0ea512c050cab':
        raise ValueError('expected original F42 build')
    if sha(build/'FCORE.BIN')!=info['resident_sha256']: raise ValueError('core mismatch')
    core=(build/'FCORE.BIN').read_bytes(); rows=[]
    for record in info['descriptor_records']:
        counts={}
        for phase in ('first','steady'):
            name=f'r{record}_{phase}'
            if phase=='steady' and name not in info['symbols']:
                counts[phase]=0
                continue
            off=info['symbols'][name]-0x80200000
            header=core[off:off+28]
            if header[:4]!=b'SFSC' or struct.unpack_from('<I',header,4)[0]!=2: raise ValueError(name)
            counts[phase]=struct.unpack_from('<I',header,20)[0]
            if name+'_groups' not in info['symbols']: raise ValueError('grouped stream required')
        # successful start: selected validator open(1)+clock checked(2)+groups(1),
        # then actual clock checked(2)+groups(1); silent vectors add optional scans.
        rows.append(dict(record=record,events=counts,minimum_event_decodes_per_start=7*sum(counts.values())))
    diag=root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic'
    src=diag/'stop-failure-02/quiet-fix/generation-guard'
    fixture=diag/'generation-guard/test_bank_generations.c'
    repo=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        (temp/'bank_fixture.c').write_text(fixture.read_text())
        includes=[temp,src,diag/'src',root/'srwf-code-recovery/driver']
        cmd=['cc','-std=c11','-O2',str(repo/'driver/test_f_bank_wait.c'),str(diag/'src/rr0_natural.c'),'-o',str(temp/'check')]
        cmd+=sum((['-I',str(x)] for x in includes),[])
        subprocess.run(cmd,check=True)
        run=subprocess.run([str(temp/'check')],check=True,text=True,capture_output=True)
    print(json.dumps(dict(build_sha256=sha(build/'build.json'),core_sha256=info['resident_sha256'],
        verified_source_count=len(info['source_sha256']),fixture_sha256=sha(fixture),
        bank_wait_fixture=run.stdout.splitlines(),score_scan_counts=rows,
        limits=['Synthetic dependencies, not observed user failure triggers.',
                'Static event work counts are not CPU cycles or measured loading latency.',
                'Seven full event passes assumes valid grouped streams and successful start; silent streams add work.']),indent=2))
if __name__=='__main__': main()
