"""Diagnose a failed historical whole-file recovery without changing its locks.

This independent audit verifies only the listed saved golden evidence. It does
not turn a rejected historical cache into an accepted cache or claim its reports
are byte-identical. Original and generated musical bytes remain local.
"""
if not __debug__:
    raise RuntimeError('Optimized Python is not permitted for recovery verification')

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
A = ROOT / 'srwf-recovery/private/astra-common-converter'
CURRENT = A / 'common-current'
CONVERTER = A / 'checkpoint-v2-work/converter-current'
sys.dont_write_bytecode = True
sys.path[:0] = [str(CURRENT), str(ROOT / 'srwf-code-recovery/tools')]
import suite
from layer_score import decode

sha = lambda data: hashlib.sha256(data).hexdigest()
canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode()

def inventory(folder):
    files = list(folder.iterdir())
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError('unexpected record entry')
    return [dict(path=p.name, bytes=p.stat().st_size, sha256=sha(p.read_bytes())) for p in sorted(files)]

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('pinned diagnostic prefix boundary: ' + old)
    return text.replace(old, new)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--generated', type=Path, required=True)
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    generated = args.generated.resolve()
    out = args.out.resolve()
    if out.exists():
        raise ValueError('fresh output required')
    lock = suite.verify_sources()
    subprocess.run([sys.executable, '-B', '-c', 'import run; run.verify()'], cwd=CONVERTER, check=True)
    golden = json.loads((CONVERTER / 'GOLDEN.json').read_text())
    samples_golden = json.loads((A / 'all65-candidate-verification.json').read_text())['rows']
    raw = suite.verify_original('BGM.BIN', lock)
    driver = suite.verify_original('SDDRVS.TSK', lock)
    workspace = generated / 'workspace'
    cache = args.cache.resolve() if args.cache else workspace / 'srwf-recovery/private/astra-common-converter/common-candidate-batch-v4'
    sample_cache = workspace / 'srwf-recovery/private/timer-all65-drybuild'
    batch = json.loads((cache / 'batch-report.json').read_text())
    refused = sorted(row['record'] for row in batch['failures'])
    assert batch['completed_registrations'] == 65
    assert refused == golden['expected_vab_blocked']
    out.mkdir(parents=True)
    rows = []
    note_count = profile_count = vab_count = streams = total_files = 0
    for expected in golden['v4_records']:
        i = expected['record']
        folder = cache / f'record-{i}'
        files = inventory(folder)
        assert len(files) == expected['file_count']
        total_files += len(files)
        digest = sha(canonical(files))
        sample = golden['sample_cache'][i]
        sample_folder = sample_cache / f'layer-{i}'
        if sample['status'] == 'pass':
            assert sha((sample_folder / 'samples.adpcm').read_bytes()) == sample['sample_sha256']
            assert sha((sample_folder / 'instruments.json').read_bytes()) == sample['instruments_sha256']
        else:
            actual = json.loads((sample_folder / 'cache-row.json').read_text())
            assert actual['expected_source_rejection'] == sample['reason']
        assert samples_golden[i]['record'] == i
        assert sha((folder / 'samples.adpcm').read_bytes()) == samples_golden[i]['sample_sha256']
        profile = json.loads((folder / 'stream-profile.json').read_text())
        count = 0
        for phase in ('first', 'steady'):
            path = folder / (phase + '.sfsc')
            if path.exists():
                _, events = decode(path.read_bytes(), profile=profile)
                count += sum(event['type'] == 'note' for event in events)
                streams += 1
        assert count == samples_golden[i]['musical_notes_preserved']
        note_count += count
        profile_count += (folder / 'profile.c').exists()
        vab_count += (folder / 'staged.vh').exists()
        rows.append(dict(record=i, file_count=len(files), current_full_record_sha256=digest,
                         historical_full_record_sha256=expected['sha256'],
                         historical_full_record_match=digest == expected['sha256'],
                         final_samples_match_saved_v3=True, layer_notes=count))
    assert (note_count, profile_count, vab_count, streams, total_files) == (268911, 65, 51, 126, 1186)

    # Separately execute the already pinned descriptor-only prefix, with an
    # explicit diagnostic input root. The historical generate()/verify_cache()
    # entry is not called, patched, monkey-patched, or reported as passing.
    d = out / 'descriptors'
    d.mkdir()
    spec = importlib.util.spec_from_file_location('recovery_source_metadata', A / 'runtime_lfo_bridge/metadata.py')
    metadata = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metadata)
    for i in range(65):
        folder = cache / f'record-{i}'
        start, end, _, _ = struct.unpack_from('>4I', raw, i * 16)
        _, data = metadata.build(raw[start:end], driver,
                                 json.loads((folder / 'shared-plans.json').read_text()),
                                 json.loads((folder / 'instruments.json').read_text())['samples'],
                                 json.loads((folder / 'disabled-lfo-proofs.json').read_text()))
        assert sha(data) == lock['golden']['source_metadata_sha256'][i], ('metadata mismatch', i)
        (d / f'metadata-{i}.bin').write_bytes(data)
    source = A / 'all65-resident-audit/measure.py'
    prefix = source.read_text()
    boundary = "flags=['-target'"
    assert prefix.count(boundary) == 1
    prefix = prefix[:prefix.index(boundary)]
    changes = [
        ("BATCH=P.parent/'common-candidate-batch-v3'", 'BATCH=DIAGNOSTIC_CACHE'),
        ("s+='struct slr_pool measured_lfo_pool;", "s+='const unsigned char measured_index_table_reservation[640]={0};\\nstruct slr_pool measured_lfo_pool;"),
        ("G=P/'generated'", 'G=DIAGNOSTIC_OUT'),
        ("sidecar=BRIDGE/'generated'/f'record-{rec}.bin'", "sidecar=DIAGNOSTIC_OUT/f'metadata-{rec}.bin'"),
        ('technical_songs[64]', 'technical_songs[65]'),
        ('technical_songs,64', 'technical_songs,65'),
        ('technical_assets[64]', 'technical_assets[65]'),
        ('i<64', 'i<65'),
    ]
    for old, new in changes:
        prefix = replace_once(prefix, old, new)
    scope = dict(__file__=str(A / 'all65-disc-layout/measure_full65.py'),
                 __name__='recovery_diagnostic_descriptor_prefix',
                 DIAGNOSTIC_CACHE=cache, DIAGNOSTIC_OUT=d)
    exec(compile(prefix, str(source) + '::<recovery-diagnostic-prefix>', 'exec'), scope)
    descriptor_proof = []
    for name in ('all65_assets.c', 'streams.S'):
        data = (d / name).read_bytes()
        normalized = data
        if name == 'streams.S':
            text = data.decode().replace(str(cache), str(A / 'common-candidate-batch-v4'))
            for i in range(65):
                text = text.replace(str(d / f'metadata-{i}.bin'), str(A / f'runtime_lfo_bridge/generated/record-{i}.bin'))
            normalized = text.replace(str(ROOT), '/workspace/scratch/879b949cdddc').encode()
        assert sha(normalized) == lock['golden']['descriptor_sha256'][name], ('descriptor mismatch', name)
        descriptor_proof.append(dict(name=name, canonical_sha256=sha(normalized), matches_saved_golden=True))

    suite.verify_sources()
    result = dict(status='PASS_INDEPENDENT_RECOVERY_ASSET_AND_DESCRIPTOR_AUDIT',
                  historical_exact_recovery='FAILED_AND_NOT_RELABELED',
                  historical_full_record_matches=[r['record'] for r in rows if r['historical_full_record_match']],
                  historical_full_record_mismatches=[r['record'] for r in rows if not r['historical_full_record_match']],
                  registrations=65, profiles=profile_count, staged_vabs=vab_count,
                  layer_notes=note_count, encoded_streams=streams, record_files=total_files,
                  original_sample_cache_matches=62, expected_sample_refusals=[7, 8, 61],
                  final_sample_hashes_match_saved_v3=65, source_metadata_golden_matches=65,
                  descriptor_proof=descriptor_proof, rows=rows,
                  diagnostic_descriptor_rows_sha256=sha(canonical(scope['rows'])),
                  report_serialization_issue='Both success builders serialize files from unsorted Path.iterdir(); order depends on filesystem. Old successful report bodies are unavailable, so this is not proof that it is the only mismatch.',
                  limits=['No historical source lock or golden changed.',
                          'No claim that all 1186 files match the historical cache.',
                          'No game, sound, timing, full-loop or cue-mapping acceptance.',
                          '14 live DSP bus 2/4 refusals retained; record 9 timing remains conditional.'])
    (out / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'rows'}, indent=2))

if __name__ == '__main__':
    main()
