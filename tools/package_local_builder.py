#!/usr/bin/env python3
"""Package only the self-authored local builder sources, never game assets.

Run from any directory: python tools/package_local_builder.py --output /path/builder.zip
The ZIP has a srwf-work/ root and a static, byte-hashed SOURCE_INVENTORY.json.
AST import discovery does not execute any generator or import third-party code.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import zipfile

ENTRYPOINTS = (
    'apply_local_music.py', 'package_local_builder.py', 'ss_convert_trial.py',
    'ss_control_analysis.py', 'ss_envelope_plan.py', 'trial_vab.py',
    'ss_prepare_native_trial.py', 'trial_reverb_ab.py',
    'psf_trial_archive.py', 'build_psf_resident.py', 'psf_trial_media.py',
)
OPTIONAL = ('profiles/local-build.json', 'docs/LOCAL_BUILD.md',
            'docs/LOCAL_MUSIC_BUILD.md')
DRIVER_SUFFIXES = {'.c', '.h', '.S', '.ld'}


def safe_read(root, relative):
    """Reject symlinks (including ancestors), non-source paths and binary text."""
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('unsafe relative path: ' + str(rel))
    path = root
    for part in rel.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError('symlink forbidden: ' + str(rel))
    if not path.is_file():
        raise ValueError('required source missing: ' + str(rel))
    data = path.read_bytes()
    data.decode('utf-8')
    if b'\0' in data:
        raise ValueError('binary content forbidden: ' + str(rel))
    return data


def collect(root):
    root = Path(root).resolve()
    pending = list(ENTRYPOINTS)
    blobs, imports, external = {}, {}, set()
    while pending:
        filename = pending.pop()
        rel = 'tools/' + filename
        if rel in blobs:
            continue
        data = safe_read(root, rel)
        tree = ast.parse(data, filename=rel)
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(x.name.split('.')[0] for x in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    raise ValueError('relative import requires explicit packaging support: ' + rel)
                if node.module:
                    modules.add(node.module.split('.')[0])
        local = []
        for name in sorted(modules):
            target = root / 'tools' / (name + '.py')
            if target.exists() or target.is_symlink():
                local.append('tools/' + name + '.py')
                pending.append(name + '.py')
            elif (root / 'tools' / name).is_dir():
                raise ValueError('local package requires explicit packaging support: ' + name)
            else:
                external.add(name)
        blobs[rel] = data
        imports[rel] = local
    for path in sorted((root / 'driver').rglob('*')):
        if path.suffix in DRIVER_SUFFIXES and not path.name.startswith('test_'):
            rel = path.relative_to(root).as_posix()
            blobs[rel] = safe_read(root, rel)
    if 'driver/link/resident.ld' not in blobs:
        raise ValueError('resident linker script missing')
    for rel in OPTIONAL:
        if (root / rel).exists() or (root / rel).is_symlink():
            data = safe_read(root, rel)
            if rel.endswith('.json'):
                json.loads(data)
            blobs[rel] = data
    inventory = {
        'schema': 1,
        'purpose': 'Source-only local reconstruction; user-supplied originals required.',
        'provenance': {
            'repository': 'nabu1979/romhack-srwf-rebuild',
            'selection': 'Self-authored generator entrypoints, recursive static local imports, driver sources, and selected local-build documentation/profile.',
            'limitations': 'Hashes attest packaged bytes, not authorship or a successful game build. Dynamic imports and subprocess dependencies must be reviewed separately.',
            'excluded': ['private/', 'original game data', 'generated scores/tables/VH/VB',
                         'ROM/ISO/BIN/CHD/BIOS', 'third-party tool binaries/source', 'credentials'],
        },
        'entrypoints': ['tools/' + n for n in ENTRYPOINTS],
        'local_imports': dict(sorted(imports.items())),
        'external_import_names': sorted(external),
        'files': [{'path': rel, 'bytes': len(data),
                   'sha256': hashlib.sha256(data).hexdigest()}
                  for rel, data in sorted(blobs.items())],
    }
    return blobs, inventory


def package(root, output):
    blobs, inventory = collect(root)
    # Snapshot all input bytes before creating output, and never replace a source.
    output = Path(output).resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('output must be a .zip file')
    if output.exists():
        raise FileExistsError('refusing to overwrite existing output: ' + str(output))
    payload = dict(blobs)
    payload['SOURCE_INVENTORY.json'] = (json.dumps(inventory, ensure_ascii=False, indent=2) + '\n').encode()
    with output.open('xb') as f:
        with zipfile.ZipFile(f, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for rel, data in sorted(payload.items()):
                info = zipfile.ZipInfo('srwf-work/' + rel, (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data)
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP CRC verification failed')
        for rel, data in payload.items():
            if z.read('srwf-work/' + rel) != data:
                raise ValueError('ZIP readback mismatch: ' + rel)
    return {'file_count': len(blobs), 'bytes': output.stat().st_size,
            'sha256': hashlib.sha256(output.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.root, args.output), indent=2))


if __name__ == '__main__':
    main()
