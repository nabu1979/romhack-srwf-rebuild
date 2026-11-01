#!/usr/bin/env python3
"""Run existing native/layer/bridge/lifecycle fixtures with cached voice lookup."""
import argparse,sys,tempfile
from pathlib import Path
from rebuild_voice_index import generate

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args()
 root=a.workspace.resolve();sys.path.insert(0,str(root/'srwf-recovery/private/astra-common-converter/common-current'))
 import suite
 lock=suite.verify_sources()
 with tempfile.TemporaryDirectory() as t:
  out=Path(t);source,header=generate((suite.N/'srwf_layer_native.c').read_text(),(suite.N/'srwf_layer_native.h').read_text())
  (out/'srwf_layer_native.c').write_text(source);(out/'srwf_layer_native.h').write_text(header)
  suite.SOURCES=[out/'srwf_layer_native.c' if x.name=='srwf_layer_native.c' else x for x in suite.SOURCES]
  suite.FLAGS+=['-include',str(out/'srwf_layer_native.h')]
  result=suite.run_host(out,lock)
  print(result['status'],len(result['scenarios']),'unchanged golden scenarios, ASan/UBSan')
if __name__=='__main__':main()
