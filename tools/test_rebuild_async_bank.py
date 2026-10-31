#!/usr/bin/env python3
import argparse,json,subprocess,tempfile
from pathlib import Path
from rebuild_async_bank import generate,SOURCE_SHA

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args()
 root=a.workspace.resolve();diag=root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic';src=diag/'stop-failure-02/quiet-fix/generation-guard'
 repo=Path(__file__).resolve().parents[1]
 with tempfile.TemporaryDirectory() as temp:
  temp=Path(temp);(temp/'rr0_bank_generations.c').write_text(generate((src/'rr0_bank_generations.c').read_bytes()))
  (temp/'bank_fixture.c').write_bytes((diag/'generation-guard/test_bank_generations.c').read_bytes())
  cmd=['cc','-std=c11','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',str(repo/'driver/rebuild/test_async_bank.c'),str(diag/'src/rr0_natural.c'),'-o',str(temp/'test')]
  cmd+=sum((['-I',str(x)] for x in [temp,src,diag/'src',root/'srwf-code-recovery/driver']),[])
  subprocess.run(cmd,check=True);subprocess.run([str(temp/'test')],check=True)
 print(json.dumps({'baseline_source_sha256':SOURCE_SHA,'limits':['Synthetic MMIO. Native timing and integration not yet verified.','Record9 specialized RR0 adapter is a separate remaining migration.']}))
if __name__=='__main__':main()
