"""Focused source-only checks in a fresh restored workspace; no original assets."""
from pathlib import Path
import argparse
import ast
import json
import os
import struct
import subprocess
import sys

def run(command, cwd, env=None):
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError('command failed: ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
    return result.stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace.resolve()
    private = root / 'srwf-recovery/private'
    fixed = private / 'family-pack-work/lfo/fixed-phrase-diagnostic'
    cpu = private / 'family-pack-work/rr0/cpu-max-clock'
    flush = private / 'family-pack-work/rr0/flush-consumption'
    assert not (private / 'ss-recovered/inputs/ss-f/files/BGM.BIN').exists()
    assert not (private / 'runtime-prerequisites/bios/scph7000.bin').exists()
    parsed = 0
    for p in root.rglob('*.py'):
        ast.parse(p.read_bytes()); parsed += 1
    sys.path[:0] = [str(fixed), str(fixed / 'rate1760')]
    import route_plan, derive_profile, vab_stage, pinned_spu1760
    body = bytes([0, 0x10]) + struct.pack('<BBBBHH', 60, 100, 0, 0, 4096, 0) + bytes([1])
    wire = b'SFSC' + struct.pack('<IIIIII', 2, 480, 0, 1, 1, len(body)) + body
    assert route_plan.notes_wire(wire)['notes'][0]['key'] == 60
    for bad in [b'', wire[:-1], wire + b'\0']:
        try: route_plan.notes_wire(bad)
        except ValueError: pass
        else: raise AssertionError('malformed synthetic stream admitted')
    assert derive_profile.unique_replace('one two', 'one', 'three') == 'three two'
    try: derive_profile.unique_replace('x x', 'x', 'y')
    except ValueError: pass
    else: raise AssertionError('ambiguous transform admitted')
    try: vab_stage.stage(b'', b'', [], {})
    except ValueError: pass
    else: raise AssertionError('unauthenticated bank admitted')
    assert pinned_spu1760.decode_block(bytes(16)) == ([0] * 28, (0, 0))
    assert pinned_spu1760.decode_oneshot(bytes([0, 1]) + bytes(14), 28) == [0] * 28
    run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC', '-O2',
         str(cpu / 'rr0_natural.c'), '-o', str(cpu / 'librr0_natural.so')], root)
    env = dict(os.environ, PYTHONPATH=str(cpu.parent))
    cpu_result = json.loads(run([sys.executable, str(cpu / 'test_cpu_max.py')], root, env))
    old_result = json.loads(run([sys.executable, str(cpu / 'test_rr0_natural.py')], root, env))
    host = json.loads(run([sys.executable, str(flush / 'host-tests/run.py')], root))
    sanitized = json.loads(run([sys.executable, str(flush / 'host-tests/run.py'), '--sanitize'], root))
    assert cpu_result['boundary_pair_cases'] == 983040
    assert old_result['interval_equivalence_cases'] == 508752
    assert host['cases'] == sanitized['cases'] == 937
    print(json.dumps({
        'status': 'PASS_FRESH_SOURCE_ONLY_FOCUSED_CHECKS',
        'python_sources_ast_parsed': parsed,
        'synthetic_fixed_route_transform_decoder_checks': 'PASS',
        'cpu_max_boundary_pairs': cpu_result['boundary_pair_cases'],
        'cpu_max_variable_intervals': cpu_result['random_intervals'],
        'cpu_max_accumulated_observations': cpu_result['accumulated_observations'],
        'legacy_interval_equivalence_cases': old_result['interval_equivalence_cases'],
        'legacy_timer2_cases': old_result['timer2_fixedphase_wrap_reset_cases'],
        'legacy_lifecycle_groups': old_result['lifecycle_case_groups'],
        'rr0_host_adapter_cases': host['cases'],
        'rr0_asan_ubsan_cases': sanitized['cases'],
        'leak_sanitizer': 'NOT_RUN; executor ptrace compatibility, not leak-check acceptance',
        'original_game_bios_audio_supplied': False,
        'limits': ['Focused host/source checks only; prior MIPS/native/GUI reports preserved, not rerun here.',
                   'No private waveform generation, game playback, subjective quality or fullresident qualification.'],
    }, indent=2))

if __name__ == '__main__':
    main()
