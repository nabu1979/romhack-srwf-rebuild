"""Create a new deterministic, explicitly identified local catalog candidate.

This does not repair, reseal, or pass the historical failed recovery. The input
must already have been regenerated from the authenticated originals and source.
The independently checked runtime cache is a NEW candidate with a NEW identity.
"""
if not __debug__:
    raise RuntimeError('Optimized Python is not permitted for candidate admission')

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
A = ROOT / 'srwf-recovery/private/astra-common-converter'
sha = lambda data: hashlib.sha256(data).hexdigest()
canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode()

def inventory(folder):
    entries = list(folder.iterdir())
    if any(p.is_symlink() or not p.is_file() for p in entries):
        raise ValueError('nonregular record input')
    return [dict(path=p.name, bytes=p.stat().st_size, sha256=sha(p.read_bytes())) for p in sorted(entries)]

def verify_candidate(path, expected_manifest_sha256):
    """Verify the new manifest, its provenance identities, and every cache byte.

    This is an integrity/admission check, not an historical-byte-parity claim.
    The expected manifest digest should be retained by the calling test runner.
    """
    path = Path(path).resolve()
    data = (path / 'CANDIDATE_MANIFEST.json').read_bytes()
    if sha(data) != expected_manifest_sha256:
        raise ValueError('new candidate identity changed')
    manifest = json.loads(data)
    assert manifest['schema'] == 'srwf-reconstructed-canonical-catalog-v1'
    assert manifest['historical_exact_recovery_passed'] is False
    assert manifest['registrations'] == 65
    for source in manifest['authored_sources']:
        assert sha((ROOT / source['path']).read_bytes()) == source['sha256']
    for name, digest in manifest['original_sha256'].items():
        assert sha((ROOT / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files' / name).read_bytes()) == digest
    for identity in manifest['saved_evidence']:
        assert sha((ROOT / identity['path']).read_bytes()) == identity['sha256']
    # Preserve BOTH source closures, not merely their lock JSON bytes.
    for lock_path, key in [(A / 'common-current/SOURCE_LOCK.json', 'sources'),
                           (A / 'checkpoint-v2-work/converter-current/SOURCE_LOCK.json', 'files')]:
        for source in json.loads(lock_path.read_text())[key]:
            actual = (ROOT / source['path']).read_bytes()
            assert len(actual) == source['bytes'] and sha(actual) == source['sha256']
    assert sha((path / 'evidence/verification.json').read_bytes()) == manifest['independent_audit_sha256']
    records = list((path / 'cache').iterdir())
    assert all(not p.is_symlink() for p in records)
    assert set(p.name for p in records) == {'batch-report.json'} | {f'record-{i}' for i in range(65)}
    assert sha((path / 'cache/batch-report.json').read_bytes()) == manifest['batch_report_sha256']
    for expected in manifest['records']:
        assert inventory(path / f'cache/record-{expected["record"]}') == expected['files']
    return sha(data)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--generated', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    generated, out = args.generated.resolve(), args.out.resolve()
    if out.exists():
        raise ValueError('fresh output required')
    original_cache = generated / 'workspace/srwf-recovery/private/astra-common-converter/common-candidate-batch-v4'
    out.mkdir(parents=True)
    cache = out / 'cache'
    cache.mkdir()
    changes = []
    records = []
    for i in range(65):
        source = original_cache / f'record-{i}'
        old_inventory = inventory(source)
        destination = cache / source.name
        destination.mkdir()
        for row in old_inventory:
            shutil.copyfile(source / row['path'], destination / row['path'])
        report_path = destination / 'compile-report.json'
        if report_path.exists():
            before = report_path.read_bytes()
            report = json.loads(before)
            other_files = {p.name for p in destination.iterdir() if p.name != 'compile-report.json'}
            assert set(report['files']) == other_files
            for name, expected in report['files'].items():
                actual = (destination / name).read_bytes()
                assert len(actual) == expected['bytes'] and sha(actual) == expected['sha256']
            report['files'] = {name: report['files'][name] for name in sorted(report['files'])}
            after = (json.dumps(report, indent=2) + '\n').encode()
            assert json.loads(before) == json.loads(after)
            report_path.write_bytes(after)
            changes.append(dict(record=i, before_sha256=sha(before), after_sha256=sha(after),
                                parsed_json_equal=True, transformation='files object members sorted by filename'))
        current = inventory(destination)
        previous = {row['path']:row for row in old_inventory}
        for row in current:
            if row['path'] != 'compile-report.json':
                assert row == previous[row['path']], ('nonreport byte changed', i, row['path'])
        assert inventory(source) == old_inventory, ('source mutated', i)
        records.append(dict(record=i, files=current, full_record_sha256=sha(canonical(current))))
    shutil.copyfile(original_cache / 'batch-report.json', cache / 'batch-report.json')
    log = out / 'independent-audit.log'
    with log.open('w') as stream:
        subprocess.run([sys.executable, '-B', str(HERE / 'audit_regenerated_catalog.py'),
                        '--generated', str(generated), '--cache', str(cache), '--out', str(out / 'evidence')],
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    audit = json.loads((out / 'evidence/verification.json').read_text())
    assert audit['status'] == 'PASS_INDEPENDENT_RECOVERY_ASSET_AND_DESCRIPTOR_AUDIT'
    assert audit['historical_exact_recovery'] == 'FAILED_AND_NOT_RELABELED'
    sources = [HERE / 'audit_regenerated_catalog.py', HERE / 'prepare_canonical_candidate.py']
    saved = [A / 'common-current/SOURCE_LOCK.json', A / 'common-current/lock_id.py',
             A / 'checkpoint-v2-work/converter-current/SOURCE_LOCK.json',
             A / 'checkpoint-v2-work/converter-current/lock_id.py',
             A / 'checkpoint-v2-work/converter-current/GOLDEN.json',
             A / 'all65-candidate-verification.json']
    golden = json.loads((A / 'checkpoint-v2-work/converter-current/GOLDEN.json').read_text())
    manifest = dict(schema='srwf-reconstructed-canonical-catalog-v1',
                    pinned_repository_commit='11aa48f1be83cddcd5585bd24e0b612d1bf746a1',
                    historical_exact_recovery_passed=False,
                    unpublished_92_byte_identity_restored=False,
                    registrations=65, profile_count=65, staged_vab_count=51,
                    original_sha256=golden['original_sha256'],
                    authored_sources=[dict(path=str(p.relative_to(ROOT)), sha256=sha(p.read_bytes())) for p in sources],
                    saved_evidence=[dict(path=str(p.relative_to(ROOT)), sha256=sha(p.read_bytes())) for p in saved],
                    independent_audit_sha256=sha((out / 'evidence/verification.json').read_bytes()),
                    batch_report_sha256=sha((cache / 'batch-report.json').read_bytes()),
                    report_transformations=changes, records=records,
                    limits=['New candidate identity, not repaired historical identity.',
                            'Only compile-report files member ordering changed; all musical data copied byte-for-byte from the independently audited regeneration.',
                            'Historical failed whole-cache equality remains failed and recorded.',
                            'Runtime, native hooks, timing, loops, effects and audio acceptance remain separate.'])
    data = (json.dumps(manifest, indent=2) + '\n').encode()
    (out / 'CANDIDATE_MANIFEST.json').write_bytes(data)
    digest = verify_candidate(out, sha(data))
    print(json.dumps(dict(status='PASS_NEW_CANONICAL_CANDIDATE_INTEGRITY',
                          manifest_sha256=digest, records=65, reports_canonicalized=len(changes),
                          historical_exact_recovery_passed=False), indent=2))

if __name__ == '__main__':
    main()
