#!/usr/bin/env python3
import argparse,subprocess,tempfile
from pathlib import Path
from rebuild_async_rr0 import generate

def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args();root=a.workspace.resolve()
 diag=root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic';quiet=diag/'stop-failure-02/quiet-fix'
 repo=Path(__file__).resolve().parents[1];d=root/'srwf-code-recovery/driver';n=root/'srwf-recovery/private/native-entry-reconstruction/src';extra=root/'srwf-recovery/private/astra-common-converter/runtime_lfo_native'
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);s,h=generate((quiet/'src/rr0_native_adapter.c').read_bytes(),(diag/'src/rr0_native_adapter.h').read_bytes())
  (tmp/'rr0_native_adapter.c').write_text(s);(tmp/'rr0_native_adapter.h').write_text(h)
  (tmp/'rr0_fixture.c').write_bytes((quiet/'host-tests/test_adapter.c').read_bytes())
  sources=[repo/'driver/rebuild/test_async_rr0.c',repo/'driver/rebuild/fast_stop.c',tmp/'rr0_native_adapter.c',quiet/'generation-guard/rr0_bank_generations.c',diag/'src/rr0_natural.c',n/'srwf_layer_native.c',n/'native_voice_fade.c',*[d/x for x in ('srwf_voice_lease.c','srwf_voice_shadow.c','srwf_owned_voice.c','srwf_release_tail.c')]]
  subprocess.run(['cc','-std=c11','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',*sum((['-I',str(x)] for x in [repo/'driver/rebuild',tmp,quiet/'generation-guard',diag/'src',n,extra,d]),[]),*map(str,sources),'-o',str(tmp/'test')],check=True)
  subprocess.run([str(tmp/'test')],check=True)
if __name__=='__main__':main()
