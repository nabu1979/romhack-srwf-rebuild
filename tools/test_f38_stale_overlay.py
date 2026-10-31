#!/usr/bin/env python3
"""Run the same stale-token regression on restored baseline and candidate C."""
import argparse
import hashlib
import json
import resource
import subprocess
import sys
import tempfile
from pathlib import Path
from build_f38_stale_overlay import OVERLAY_SHA, SOURCE_SHA


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--overlay', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    root, out = args.workspace.resolve(strict=True), args.out.resolve()
    if out.exists() or not out.is_relative_to(root) or 'private' not in out.parts:
        p.error('report must be a fresh private workspace path')
    n = root / 'srwf-recovery/private/native-entry-reconstruction/src'
    source, overlay = n / 'srwf_layer_native.c', args.overlay.resolve(strict=True)
    if not overlay.is_relative_to(root) or sha(source) != SOURCE_SHA or sha(overlay) != OVERLAY_SHA:
        raise ValueError('source identity mismatch')
    sys.path.insert(0, str(root / 'srwf-recovery/private/astra-common-converter/common-current'))
    import suite
    driver = root / 'srwf-code-recovery/driver'
    fixture = Path(__file__).resolve().parents[1] / 'driver/test_f38_stale_reap.c'
    includes = [n, *suite.INCLUDES]
    rows = []
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        for name, src in (('baseline', source), ('candidate', overlay)):
            exe = Path(temp) / name
            cmd = ['cc', '-std=c11', '-O2', '-ffunction-sections', '-fdata-sections',
                   '-Wl,--gc-sections', str(fixture), str(src), str(driver / 'srwf_voice_lease.c'),
                   str(driver / 'srwf_voice_shadow.c'), str(driver / 'srwf_release_tail.c'), '-o', str(exe)]
            cmd += sum((['-I', str(i)] for i in includes), [])
            subprocess.run(cmd, check=True)
            def no_core():
                resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            run = subprocess.run([str(exe)], capture_output=True, text=True, preexec_fn=no_core)
            if name == 'baseline' and (run.returncode == 0 or 'native.valid[22]' not in run.stderr):
                raise ValueError('baseline did not exhibit the expected stale-token failure')
            if name == 'candidate' and (run.returncode != 0 or 'stale token cleared' not in run.stdout):
                raise ValueError('candidate failed regression')
            rows.append({'case': name, 'returncode': run.returncode})
    result = {'status': 'PASS_STALE_TOKEN_CANDIDATE_REGRESSION', 'source_sha256': SOURCE_SHA,
              'overlay_sha256': OVERLAY_SHA, 'cases': rows,
              'tests': ['stale epoch mismatch clears old valid flag', 'stale native record mismatch clears flag',
                        'owned token is retained', 'newer differently identified token is retained',
                        'no voice record, SPU shadow, dirty flag, lease or epoch is written'],
              'limits': ['Host synthetic C fixture; no game, interrupt race, audible or hardware execution.',
                         'A later released voice remains subject to original ownership and bank-lifetime guards.']}
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
