#!/usr/bin/env python3
import argparse,json,subprocess,tempfile
from pathlib import Path
from rebuild_async_bank import generate,SOURCE_SHA,scope_custom,retire_silent_release

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--scope-bank',action='store_true');p.add_argument('--retire-release',action='store_true');a=p.parse_args()
 root=a.workspace.resolve();diag=root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic';src=diag/'stop-failure-02/quiet-fix/generation-guard'
 repo=Path(__file__).resolve().parents[1]
 with tempfile.TemporaryDirectory() as temp:
  temp=Path(temp);s=generate((src/'rr0_bank_generations.c').read_bytes())
  if a.scope_bank:s=scope_custom(s)
  if a.retire_release:s=retire_silent_release(s)
  (temp/'rr0_bank_generations.c').write_text(s)
  fixture=(diag/'generation-guard/test_bank_generations.c').read_text()
  if a.scope_bank:fixture=fixture.replace('static void prepare(void){reset();loaded(1);','static void prepare(void){reset();custom_banks=0;loaded(1);rbg_mark_custom(1);')
  (temp/'bank_fixture.c').write_text(fixture)
  cmd=['cc','-std=c11','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',str(repo/'driver/rebuild/test_async_bank.c'),str(diag/'src/rr0_natural.c'),'-o',str(temp/'test')]
  if a.scope_bank:cmd+=['-DSRB_SCOPED=1']
  if a.retire_release:cmd+=['-DSRB_RETIRE=1']
  cmd+=sum((['-I',str(x)] for x in [temp,src,diag/'src',root/'srwf-code-recovery/driver']),[])
  subprocess.run(cmd,check=True);subprocess.run([str(temp/'test')],check=True)
 print(json.dumps({'baseline_source_sha256':SOURCE_SHA,'limits':['Synthetic MMIO. Native timing and integration not yet verified.','Record9 observer is covered separately by test_rebuild_async_rr0.py.']}))
if __name__=='__main__':main()
