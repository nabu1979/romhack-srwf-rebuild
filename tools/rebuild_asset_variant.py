"""Explicit, hash-bound private asset substitution for isolated diagnostics."""
import hashlib, json, re
from pathlib import Path

def load(path, workspace):
    path = path.resolve(strict=True)
    if not path.is_relative_to(workspace):
        raise ValueError('variant must be inside restored workspace')
    data = json.loads(path.read_text())
    if data['status'] != 'ISOLATED_SAMPLE_DENSITY_DIAGNOSTIC' or data['record'] != 5:
        raise ValueError('unreviewed asset variant scope')
    files = {}
    for name, row in data['files'].items():
        p = (path.parent / name).resolve(strict=True)
        if not p.is_relative_to(path.parent) or hashlib.sha256(p.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('variant input mismatch: ' + name)
        files[name] = p
    required = {'first.sfsc','first.groups','steady.sfsc','steady.groups','metadata.bin','staged.vh','samples.adpcm'}
    if set(files) != required:
        raise ValueError('variant asset set mismatch')
    return data, files, hashlib.sha256(path.read_bytes()).hexdigest()

def streams(source, files, expected):
    for label, name in [('r5_first','first.sfsc'),('r5_first_groups','first.groups'),
                        ('r5_steady','steady.sfsc'),('r5_steady_groups','steady.groups'),
                        ('r5_source_lfo','metadata.bin')]:
        pattern = r'(?m)^' + label + r':\n\.incbin "([^"]+)"$'
        found = re.findall(pattern, source)
        if len(found) != 1:
            raise ValueError('stream source shape: ' + label)
        old = Path(found[0])
        if hashlib.sha256(old.read_bytes()).hexdigest() != expected[name]:
            raise ValueError('baseline embedded asset mismatch: ' + name)
        if old.stat().st_size != files[name].stat().st_size:
            raise ValueError('variant changes fixed stream/sidecar extent')
        source = re.sub(pattern, lambda m: label + ':\n.incbin "' + str(files[name]) + '"', source)
    return source
