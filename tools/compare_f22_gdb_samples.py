#!/usr/bin/env python3
"""Compare two identified debugger sample sets; not a performance profile."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

EXPECTED = {
    'converted': 'd514d93d36f4653ddf198a39fb56e0ab6542c9f367a1407d3c777823d8a49b23',
    'native': 'fb5cc522e2608b5a5f6ad0e9bccd6b03d2dd5496c953f429ae2739ef4fc2dcbc',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*EXPECTED, 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError('output already exists')
    rows = {}
    for name, expected in EXPECTED.items():
        raw = getattr(a, name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('sample identity mismatch')
        d = json.loads(raw)
        if d['sample_count'] != 120 or len(d['pc']) != 120 or d['fault_first'] or d['fault_last']:
            raise ValueError('unexpected sample fields')
        counts = Counter('near_native_flush' if 0x80102a80 <= pc <= 0x80102b04 else
                         'other_native' if 0x80000000 <= pc < 0x80200000 else
                         'resident' if 0x80200000 <= pc < 0x80400000 else 'other' for pc in d['pc'])
        if name == 'converted' and (d['record_first'], d['record_last'], d['bound_first'], d['bound_last']) != (7, 7, 1, 1):
            raise ValueError('unexpected converted player')
        if name == 'converted' and d['source_steps_last'] <= d['source_steps_first']:
            raise ValueError('converted score did not progress')
        if name == 'native' and (d['bound_first'] or d['bound_last'] or d['main_last'] <= d['main_first']):
            raise ValueError('unexpected native player')
        rows[name] = {'sample_sha256': expected, 'counts': dict(counts)}
    if rows['converted']['counts']['near_native_flush'] != 98 or rows['native']['counts']['near_native_flush'] != 120:
        raise ValueError('unexpected census')
    result = {'status': 'GDB_PC_CONTROL_CONCENTRATION_NOT_PROFILE', 'cases': rows,
              'limits': ['Each pause/resume perturbs execution; host time is not randomized guest cycles.',
                         'Different songs, builds and phases; not a controlled speed comparison.',
                         'A high concentration in both cases cannot identify a slowdown bottleneck.',
                         'No audio, media, state or RAM is exported.']}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
