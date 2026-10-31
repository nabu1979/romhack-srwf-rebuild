#!/usr/bin/env python3
"""Differential test of new batched clock against the exact F42 reference clock."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--workspace',type=Path,required=True);p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--prepared',type=Path)
 a=p.parse_args();root=a.workspace.resolve();build=a.build.resolve();out=a.out.resolve()
 if out.exists() or not out.is_relative_to(root):raise ValueError('fresh private output inside workspace required')
 info=json.loads((build/'build.json').read_text())
 if info['resident_sha256']!='6bf1c4176fb92e3836c316dc6425ed635f6a34cf4037325b0cb0ea512c050cab':raise ValueError('F42 build required')
 for path,h in info['source_sha256'].items():
  if hashlib.sha256((root/path).read_bytes()).hexdigest()!=h:raise ValueError(path)
 sys.path.insert(0,str(root/'srwf-recovery/private/astra-common-converter/common-current'));import suite
 repo=Path(__file__).resolve().parents[1];driver=root/'srwf-code-recovery/driver'
 out.mkdir(parents=True)
 sources=[repo/'driver/rebuild/test_source_batch.c',repo/'driver/rebuild/source_batch.c',repo/'driver/rebuild/prepared_clock.c',*[driver/('srwf_'+x+'.c') for x in ('layer_clock','layer_stream','source_tempo')],build/'assets.c',build/'streams.S',*sorted(build.glob('profile-*.c'))]
 cmd=['cc','-std=c11','-O2','-g','-fsanitize=undefined','-fno-sanitize-recover=all']
 if a.prepared:
  sources.append(a.prepared.resolve(strict=True));cmd.append('-DSRB_COMPILED_TEMPLATES=1')
 cmd+=sum((['-I',str(i)] for i in [repo/'driver/rebuild',*suite.INCLUDES]),[])
 cmd+=[str(x) for x in sources]+['-o',str(out/'test')]
 subprocess.run(cmd,check=True)
 run=subprocess.run([str(out/'test')],text=True,capture_output=True)
 if run.returncode:
  print(run.stdout);print(run.stderr,file=sys.stderr);run.check_returncode()
 (out/'result.txt').write_text(run.stdout);print(run.stdout)
if __name__=='__main__':main()
