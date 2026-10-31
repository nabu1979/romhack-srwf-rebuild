#!/usr/bin/env python3
"""Create a private, hash-checked candidate for stale native-voice bookkeeping."""
import argparse
import hashlib
from pathlib import Path

SOURCE_SHA = '9c76358c5224fb9dc639a15614d8245911c7066205693ba6b33c639ad03b2b38'
OVERLAY_SHA = '5d95d2374c5788ddfb38e83665c3748df7d6f413577c7f13834ec0ea3d97abaa'
OLD = '  if(j==24){retire(a,a->notes[i].id);a->notes[i].live=0;a->stolen++;}'
NEW = '''  if(j==24){
   /* The old token has already failed both ownership guards. Drop only its
    * stale local bookkeeping while still locked; never touch the new owner. */
   for(j=0;j<24;j++)if(a->native->valid[j]&&a->native->notes[j].note==a->notes[i].id)
    a->native->valid[j]=0;
   retire(a,a->notes[i].id);a->notes[i].live=0;a->stolen++;
  }'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    root, out = args.workspace.resolve(strict=True), args.out.resolve()
    if out.exists() or not out.is_relative_to(root) or 'private' not in out.parts:
        p.error('output must be a fresh file within the private workspace')
    source = root / 'srwf-recovery/private/native-entry-reconstruction/src/srwf_layer_native.c'
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError('source identity mismatch')
    text = data.decode('utf-8')
    if text.count(OLD) != 1:
        raise ValueError('stale-token preimage mismatch')
    result = text.replace(OLD, NEW).encode()
    if hashlib.sha256(result).hexdigest() != OVERLAY_SHA:
        raise ValueError('candidate identity mismatch')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(result)
    print('private candidate sha256', OVERLAY_SHA)


if __name__ == '__main__':
    main()
