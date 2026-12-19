"""Reject weakened assertions and unsafe/reused output paths before generation."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
if not __debug__:
    raise RuntimeError('Contract test assertions required')
P=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(P.parents[1]/'astra-common-converter/common-current'))
import suite

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    out=ap.parse_args().out.resolve()
    if P not in out.parents or out.exists():
        raise ValueError('Fresh stage-local contract output required')
    out.mkdir()
    results=[]
    for flag in ('-O','-OO'):
        target=out/f'{flag[1:]}-must-not-exist'
        run=subprocess.run([sys.executable,flag,str(P/'run.py'),'--out',str(target)],text=True,capture_output=True)
        assert run.returncode and 'optimized Python is refused' in run.stderr and not target.exists()
        results.append(dict(case=flag,rejected=True,output_created=False))
    for name,target,reason in [('existing',out,'Fresh generated/'),('escape',P.parent/'invalid-contract-output','Output must stay under catalog-tests/')]:
        existed=target.exists()
        run=subprocess.run([sys.executable,str(P/'run.py'),'--out',str(target)],text=True,capture_output=True)
        assert run.returncode and reason in run.stderr and target.exists()==existed
        results.append(dict(case=name,rejected=True,existence_unchanged=True))
    flags=suite.FLAGS[:1]+['-I',str(P.parent/'src')]+suite.FLAGS[1:]
    run=subprocess.run(flags+['-DNDEBUG','-c',str(P/'catalog_diff.c'),'-o',str(out/'must-not-exist.o')],env=suite.ENV,text=True,capture_output=True)
    assert run.returncode and 'This diagnostic requires assertions enabled' in run.stderr and not(out/'must-not-exist.o').exists()
    results.append(dict(case='NDEBUG',rejected=True,object_created=False))
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in [P/'run.py',P/'catalog_diff.c',P/'test_contract.py']}
    report=dict(status='PASS_FAIL_CLOSED_RUNNER_CONTRACT',cases=results,source_sha256=hashes)
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
