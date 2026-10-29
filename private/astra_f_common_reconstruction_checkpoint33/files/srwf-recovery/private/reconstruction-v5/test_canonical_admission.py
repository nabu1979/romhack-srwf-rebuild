"""Synthetic negative tests; never mutate original, locked, or candidate files."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('canonical_admission_under_test', HERE / 'prepare_canonical_candidate.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sha = lambda data: hashlib.sha256(data).hexdigest()

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='canonical-admission-', dir=HERE)
        self.root = Path(self.temp.name)
        self.old_root, self.old_a = module.ROOT, module.A
        module.ROOT = self.root
        module.A = self.root / 'srwf-recovery/private/astra-common-converter'
        self.candidate = self.root / 'candidate'
        self.candidate.mkdir()
        self.payload = self.root / 'runtime.c'
        self.payload.write_bytes(b'authored runtime fixture\n')
        self.converter = self.root / 'converter.py'
        self.converter.write_bytes(b'# authored converter fixture\n')
        self.author = self.root / 'admission.py'
        self.author.write_bytes(b'# authored admission fixture\n')
        originals = self.root / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
        originals.mkdir(parents=True)
        self.original = originals / 'BGM.BIN'
        self.original.write_bytes(b'synthetic-not-game-data')
        locks = []
        for path, key, source in [(module.A / 'common-current/SOURCE_LOCK.json', 'sources', self.payload),
                                  (module.A / 'checkpoint-v2-work/converter-current/SOURCE_LOCK.json', 'files', self.converter)]:
            path.parent.mkdir(parents=True)
            row = dict(path=str(source.relative_to(self.root)), bytes=source.stat().st_size, sha256=sha(source.read_bytes()))
            path.write_text(json.dumps({key:[row]}))
            locks.append(dict(path=str(path.relative_to(self.root)), sha256=sha(path.read_bytes())))
        evidence = self.candidate / 'evidence'
        evidence.mkdir()
        self.audit = evidence / 'verification.json'
        self.audit.write_text('{"synthetic":true}\n')
        cache = self.candidate / 'cache'
        cache.mkdir()
        batch = cache / 'batch-report.json'
        batch.write_text('{"synthetic":true}\n')
        records = []
        for i in range(65):
            folder = cache / f'record-{i}'
            folder.mkdir()
            (folder / 'fixture.txt').write_bytes(str(i).encode())
            records.append(dict(record=i, files=module.inventory(folder)))
        manifest = dict(schema='srwf-reconstructed-canonical-catalog-v1',
                        historical_exact_recovery_passed=False, registrations=65,
                        authored_sources=[dict(path='admission.py',sha256=sha(self.author.read_bytes()))],
                        original_sha256={'BGM.BIN':sha(self.original.read_bytes())},
                        saved_evidence=locks,
                        independent_audit_sha256=sha(self.audit.read_bytes()),
                        batch_report_sha256=sha(batch.read_bytes()), records=records)
        self.manifest = self.candidate / 'CANDIDATE_MANIFEST.json'
        self.manifest.write_text(json.dumps(manifest))
        self.identity = sha(self.manifest.read_bytes())

    def tearDown(self):
        module.ROOT, module.A = self.old_root, self.old_a
        self.temp.cleanup()

    def accepted(self):
        return module.verify_candidate(self.candidate, self.identity)

    def rejected(self):
        with self.assertRaises((AssertionError, ValueError, FileNotFoundError, NotADirectoryError)):
            self.accepted()

    def test_valid_explicit_identity(self):
        self.assertEqual(self.accepted(), self.identity)

    def test_wrong_expected_identity(self):
        self.identity = '0' * 64
        self.rejected()

    def test_manifest_mutation(self):
        self.manifest.write_bytes(self.manifest.read_bytes() + b' ')
        self.rejected()

    def test_cached_byte_mutation(self):
        (self.candidate / 'cache/record-0/fixture.txt').write_bytes(b'changed')
        self.rejected()

    def test_extra_record_file(self):
        (self.candidate / 'cache/record-0/extra.txt').write_bytes(b'')
        self.rejected()

    def test_missing_record_file(self):
        (self.candidate / 'cache/record-0/fixture.txt').unlink()
        self.rejected()

    def test_record_file_symlink(self):
        path = self.candidate / 'cache/record-0/fixture.txt'
        path.unlink()
        path.symlink_to(self.payload)
        self.rejected()

    def test_extra_record_directory(self):
        (self.candidate / 'cache/record-65').mkdir()
        self.rejected()

    def test_original_mutation(self):
        self.original.write_bytes(b'changed synthetic input')
        self.rejected()

    def test_runtime_source_mutation(self):
        self.payload.write_bytes(b'changed runtime fixture')
        self.rejected()

    def test_converter_source_mutation(self):
        self.converter.write_bytes(b'changed converter fixture')
        self.rejected()

    def test_saved_lock_mutation(self):
        (module.A / 'common-current/SOURCE_LOCK.json').write_text('{}')
        self.rejected()

    def test_authored_helper_mutation(self):
        self.author.write_bytes(b'changed admission fixture')
        self.rejected()

    def test_audit_evidence_mutation(self):
        self.audit.write_text('{"synthetic":false}\n')
        self.rejected()

    def test_optimized_admission_fails_closed(self):
        result = subprocess.run([sys.executable, '-B', '-O', str(HERE / 'prepare_canonical_candidate.py'), '--help'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Optimized Python is not permitted for candidate admission', result.stderr)

    def test_optimized_audit_fails_closed(self):
        result = subprocess.run([sys.executable, '-B', '-O', str(HERE / 'audit_regenerated_catalog.py'), '--help'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Optimized Python is not permitted for recovery verification', result.stderr)

    def test_optimized_restore_fails_closed(self):
        result = subprocess.run([sys.executable, '-B', '-O', str(HERE / 'restore_frozen_candidate.py'), '--help'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Optimized Python is not permitted for frozen candidate recovery', result.stderr)

    def test_restore_wrong_authority_creates_no_output(self):
        output = self.root / 'must-not-be-created'
        result = subprocess.run([sys.executable, '-B', str(HERE / 'restore_frozen_candidate.py'),
                                 '--authority', str(self.candidate), '--manifest-sha256', '0' * 64,
                                 '--out', str(output)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('frozen authority identity changed', result.stderr)
        self.assertFalse(output.exists())

if __name__ == '__main__':
    unittest.main(verbosity=2)
