#!/usr/bin/env python3
"""Differential single-voice preparation/commit test against restored baseline."""
import argparse,subprocess,tempfile
from pathlib import Path
from rebuild_voice_single import generate

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args()
 repo=Path(__file__).resolve().parents[1];d=a.workspace/'srwf-code-recovery/driver'
 original=a.workspace/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/src/native_voice_fade.c'
 generated=generate(original.read_text())
 assert generated.count('srv_prepare_one(')==2 and 'svl_prepare(' not in generated
 try:generate(original.read_text().replace('svl_prepare(', 'other_prepare(',1))
 except ValueError:pass
 else:raise AssertionError('source shape guard')
 with tempfile.TemporaryDirectory() as t:
  out=Path(t)/'test'
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(d),'-I',str(repo/'driver/rebuild'),str(repo/'driver/rebuild/test_voice_single.c'),str(repo/'driver/rebuild/voice_single.c'),str(d/'srwf_voice_lease.c'),'-o',str(out)],check=True)
  subprocess.run([str(out)],check=True)
if __name__=='__main__':main()
