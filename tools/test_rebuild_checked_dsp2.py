#!/usr/bin/env python3
"""UBSan test of automatic matrix selection against the recovered calculator.

Requires private source/profile/score inputs. Writes only a local test binary.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','build','out'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    root, build, out = a.workspace.resolve(), a.build.resolve(), a.out.resolve()
    if out.exists() or not out.is_relative_to(root) or not build.is_relative_to(root):
        p.error('fresh output and build inside private workspace required')
    private = root/'srwf-recovery/private'
    meta = json.loads((build/'build.json').read_text())
    for name, expected in meta['source_sha256'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != expected:
            raise ValueError('build source mismatch: '+name)
    sys.path.insert(0, str(private/'reconstruction-v5'))
    from build_mips import suite
    from rebuild_checked_dsp2 import load
    report = json.loads((build/'reconstruction-seven-report.json').read_text())
    cert, _, _ = load(root/report['checked_dsp2']['path'], root)
    cache = private/'reconstruction-v5/canonical-candidate-v3/cache/record-10'
    for name, row in cert['runtime_artifacts'].items():
        if hashlib.sha256((cache/name).read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('fixture differs from certificate')
    out.mkdir(parents=True)
    repo = Path(__file__).resolve().parents[1]
    profiles = [root/name for name in meta['source_sha256'] if name.endswith('/profile-10.c')]
    if len(profiles) != 1:
        raise ValueError('ambiguous linked profile')
    subprocess.run(['cc','-std=c11','-O1','-g','-fsanitize=undefined','-fno-sanitize-recover=all',
                    *sum((['-I',str(i)] for i in suite.INCLUDES),[]),
                    str(repo/'driver/rebuild/test_checked_dsp2.c'),
                    str(build/'src/layer_profile_v2.c'),str(profiles[0]),
                    str(root/'srwf-code-recovery/driver/srwf_layer_stream.c'),'-o',str(out/'test')],check=True)
    subprocess.run([str(out/'test'),str(cache/'first.sfsc'),str(cache/'steady.sfsc')],check=True)

if __name__ == '__main__':
    main()
