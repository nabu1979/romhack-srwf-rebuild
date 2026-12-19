"""Rebuild the frozen NEW candidate identity from originals and saved sources.

Historical pre-canonical report hashes/timings are provenance, not regeneration
targets. All final record files and independently regenerated audit evidence MUST
match the immutable new candidate authority. No old lock is changed or waived.
"""
if not __debug__:
    raise RuntimeError('Optimized Python is not permitted for frozen candidate recovery')

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
A = ROOT / 'srwf-recovery/private/astra-common-converter'
from prepare_canonical_candidate import verify_candidate

sha = lambda data: hashlib.sha256(data).hexdigest()

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def stable_batch(value):
    # These are finite authored stage-result fields, not game musical data.
    # Timing and traceback pathname are retained only in each execution's log.
    if isinstance(value, dict):
        return {k:stable_batch(v) for k,v in value.items() if k not in ('seconds', 'traceback')}
    if isinstance(value, list):
        return [stable_batch(v) for v in value]
    return value

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--authority', type=Path, default=HERE / 'frozen-catalog-authority')
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--generated', type=Path, help='Explicit reuse of a previously original-only regenerated workspace; every final file is still checked.')
    parser.add_argument('--jobs', type=int, choices=range(1,5), default=4)
    args = parser.parse_args()
    authority = args.authority.resolve()
    out = args.out.resolve()
    need(not out.exists(), 'fresh output required')
    data = (authority / 'CANDIDATE_MANIFEST.json').read_bytes()
    need(sha(data) == args.manifest_sha256, 'frozen authority identity changed')
    manifest = json.loads(data)
    need(manifest['schema'] == 'srwf-reconstructed-canonical-catalog-v1', 'candidate schema')
    need(manifest['historical_exact_recovery_passed'] is False, 'historical failure evidence must remain explicit')
    need([r['record'] for r in manifest['records']] == list(range(65)), 'complete unique registration authority required')
    batch_bytes = (authority / 'FROZEN_BATCH_EVIDENCE.json').read_bytes()
    need(sha(batch_bytes) == manifest['batch_report_sha256'], 'frozen batch metadata identity')
    for source in manifest['authored_sources'] + manifest['saved_evidence']:
        need(sha((ROOT / source['path']).read_bytes()) == source['sha256'], 'authored source/evidence identity: ' + source['path'])
    for name, digest in manifest['original_sha256'].items():
        need(sha((ROOT / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files' / name).read_bytes()) == digest, 'original revision: ' + name)
    # Original verification entry points are used as-is for source admission.
    for folder, code in [(A / 'common-current', 'import suite; suite.verify_sources()'),
                         (A / 'checkpoint-v2-work/converter-current', 'import run; run.verify()')]:
        subprocess.run([sys.executable, '-B', '-c', code], cwd=folder, check=True)
    out.mkdir(parents=True)
    generated = args.generated.resolve() if args.generated else out / 'original-regeneration'
    legacy_returncode = None
    if args.generated is None:
        with (out / 'original-regeneration.log').open('w') as log:
            process = subprocess.run([sys.executable, '-B', str(A / 'checkpoint-v2-work/converter-current/run.py'),
                                      '--out', str(generated), '--jobs', str(args.jobs)], stdout=log, stderr=subprocess.STDOUT)
        legacy_returncode = process.returncode
        if process.returncode:
            last = (out / 'original-regeneration.log').read_text().rstrip().splitlines()[-1]
            need(process.returncode == 1 and re.fullmatch(r'ValueError: full v4 record output changed: (?:[0-9]|[1-5][0-9]|6[0-4])', last),
                 'original runner failed outside the explicitly known full-report equality boundary: ' + last)
    source = generated / 'workspace/srwf-recovery/private/astra-common-converter/common-candidate-batch-v4'
    fresh_batch = json.loads((source / 'batch-report.json').read_text())
    need(stable_batch(fresh_batch) == stable_batch(json.loads(batch_bytes)), 'fresh stage/results differ from frozen stage results')
    # Retain the NEW execution's actual timings and traceback context separately.
    shutil.copyfile(source / 'batch-report.json', out / 'fresh-execution-batch-report.json')
    candidate = out / 'candidate'
    cache = candidate / 'cache'
    cache.mkdir(parents=True)
    transformed = []
    for row in manifest['records']:
        i = row['record']
        original = source / f'record-{i}'
        entries = list(original.iterdir())
        need(all(p.is_file() and not p.is_symlink() for p in entries), 'nonregular source record entry')
        need({p.name for p in entries} == {f['path'] for f in row['files']}, 'source record filenames differ')
        destination = cache / original.name
        destination.mkdir()
        for expected in row['files']:
            before = (original / expected['path']).read_bytes()
            final = before
            if expected['path'] == 'compile-report.json':
                report = json.loads(before)
                report['files'] = {name:report['files'][name] for name in sorted(report['files'])}
                final = (json.dumps(report, indent=2) + '\n').encode()
                need(json.loads(final) == json.loads(before), 'report JSON semantics changed')
                transformed.append(dict(record=i, current_before_sha256=sha(before), final_sha256=sha(final)))
            need(len(final) == expected['bytes'] and sha(final) == expected['sha256'],
                 f'frozen final payload mismatch: record {i} / {expected["path"]}')
            (destination / expected['path']).write_bytes(final)
    # This is explicitly restored historical evidence, not the current run log.
    (cache / 'batch-report.json').write_bytes(batch_bytes)
    with (out / 'independent-audit.log').open('w') as log:
        subprocess.run([sys.executable, '-B', str(HERE / 'audit_regenerated_catalog.py'),
                        '--generated', str(generated), '--cache', str(cache), '--out', str(candidate / 'evidence')],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    need(sha((candidate / 'evidence/verification.json').read_bytes()) == manifest['independent_audit_sha256'],
         'independently regenerated frozen audit evidence differs')
    (candidate / 'CANDIDATE_MANIFEST.json').write_bytes(data)
    verified = verify_candidate(candidate, args.manifest_sha256)
    # The old runner may have stopped before these original refusal tests.
    stages = generated / 'workspace/srwf-recovery/private/astra-common-converter'
    tests = []
    for folder, name in [('rr0-gate-lowering', 'test_lowering.py'), ('rr0-profile-candidate', 'test_rr0_profile.py')]:
        with (out / (folder + '.log')).open('w') as log:
            subprocess.run([sys.executable, '-B', name, '-v'], cwd=stages / folder,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        tests.append(folder)
    verify_candidate(candidate, args.manifest_sha256)
    result = dict(status='PASS_FROZEN_NEW_CANDIDATE_RECOVERY', manifest_sha256=verified,
                  registrations=65, final_record_files=1186, reports_canonicalized=len(transformed),
                  new_candidate_all_final_files_match_frozen_authority=True,
                  historical_failed_cache_not_relabelled=True,
                  historical_before_report_hashes_not_used_as_regeneration_targets=True,
                  restored_batch_report_is_historical_metadata=True,
                  current_execution_batch_report='fresh-execution-batch-report.json',
                  supplied_prior_regeneration=args.generated is not None,
                  legacy_runner_returncode=legacy_returncode,
                  original_rr0_test_suites_passed=tests,
                  original_regeneration_path=str(generated),
                  current_report_transformations=transformed,
                  limits=['No game/media/audio/timing acceptance.',
                          'This reconstructs the NEW canonical identity, never the unavailable unpublished 92-file identity or failed historical full cache.'])
    (out / 'RESTORE_RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'current_report_transformations'}, indent=2))

if __name__ == '__main__':
    main()
