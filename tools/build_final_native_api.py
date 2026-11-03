#!/usr/bin/env python3
"""Build Final O32 engine-call adapter after authenticating its native targets."""
import argparse, hashlib, json, os, subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','zig','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();repo=Path(__file__).resolve().parents[1]
    m=json.loads((repo/'manifests/final-native-api-20261103.json').read_text());exe=a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest()!=m['exe_sha256']:raise ValueError('Final executable identity')
    for row in m['functions']:
        off=int(row['address'],16)-0x80010000+0x800
        if hashlib.sha256(exe[off:off+row['window_bytes']]).hexdigest()!=row['sha256']:raise ValueError(row['symbol'])
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output required')
    a.out.mkdir(parents=True)
    src=repo/'driver/final/native_api.S';obj=a.out/'native_api.o'
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'))
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-mno-abicalls','-fno-pic','-c',str(src),'-o',str(obj)],check=True,env=env)
    undefined=subprocess.check_output(['nm','-u',str(obj)],text=True).split()
    if undefined!=['U','srwf_psf_enter_critical']:raise ValueError('unexpected undefined symbols')
    (a.out/'build.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),native_targets_verified=len(m['functions']),gp=m['gp'],linked=False,runtime_validated=False),indent=2)+'\n')
if __name__=='__main__':main()
