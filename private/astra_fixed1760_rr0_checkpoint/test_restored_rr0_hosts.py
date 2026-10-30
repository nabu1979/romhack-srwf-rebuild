"""Focused restored-source host tests. No original game/BIOS/asset reads.

All binaries/reports go to the caller's fresh --out directory. Source snapshots
are never changed. Historical absolute-path wrappers and pinned MIPS build steps
are deliberately not executed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    root = args.workspace.resolve(); out = args.out.resolve()
    if out.exists(): raise ValueError('fresh output directory required')
    out.mkdir(parents=True)
    d = root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic'
    driver = root/'srwf-code-recovery/driver'
    native = root/'srwf-recovery/private/native-entry-reconstruction/src'
    adapter = root/'srwf-recovery/private/astra-common-converter/runtime_lfo_native'
    shared = [native/'srwf_layer_native.c', native/'native_voice_fade.c'] + [driver/n for n in (
        'srwf_voice_lease.c', 'srwf_voice_shadow.c', 'srwf_owned_voice.c', 'srwf_release_tail.c')]
    quiet = d/'stop-failure-02/quiet-fix'
    jobs = [
        ('run_domain', [d/'run-domain/test_run_domain.c', d/'run-domain/rr0_run_domain.c'], [d/'run-domain', d/'src']),
        ('bank_generations', [d/'generation-guard/test_bank_generations.c', d/'src/rr0_natural.c'],
         [driver, d/'src']),
        ('resident_adapter', [d/'host-tests/test_adapter.c', d/'src/rr0_native_adapter.c', d/'src/rr0_natural.c', *shared],
         [d/'src', native, adapter, driver]),
        ('quiet_fix_adapter', [quiet/'host-tests/test_adapter.c', quiet/'src/rr0_native_adapter.c',
                               quiet/'generation-guard/rr0_bank_generations.c', d/'src/rr0_natural.c', *shared],
         [quiet/'generation-guard', quiet/'src', d/'src', native, adapter, driver]),
    ]
    rows = []
    for name, sources, includes in jobs:
        for sanitize in (False, True):
            flags = ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else ['-O2']
            dest = out/(name + ('-sanitized' if sanitize else ''))
            cmd = ['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',*flags]
            cmd += [f'-I{x}' for x in includes] + list(map(str,sources)) + ['-o',str(dest)]
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            r = subprocess.run([str(dest)], check=True, capture_output=True, text=True,
                               env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
            rows.append(dict(test=name,sanitized=sanitize,status='PASS',stdout=r.stdout.strip(),
                source_sha256={str(x.relative_to(root)):hashlib.sha256(x.read_bytes()).hexdigest() for x in sources}))
    result = dict(status='PASS_FOCUSED_RESTORED_RR0_HOST_TESTS',runs=rows,
        original_game_bios_assets_supplied=False,source_mutated=False,
        limits=['Host/synthetic memory tests, not actual native game/MMIO/GUI/audio/WCET.',
                'No pinned MIPS/compiler/original-dependent runner executed.',
                'Leak sanitizer disabled for ptrace compatibility; not a leak-check pass.'])
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
