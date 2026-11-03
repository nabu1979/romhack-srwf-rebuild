#!/usr/bin/env python3
"""Find relocation-tolerant F hook neighborhoods in Final; never patch them.
Candidates require independent operand/data-flow review and runtime validation.
"""
import argparse, hashlib, json, struct
from pathlib import Path


def normalize(data):
    out = bytearray()
    for (w,) in struct.iter_unpack('<I', data[:len(data)//4*4]):
        op = w >> 26
        if op in (2, 3): w &= 0xfc000000
        elif op in (1, 4, 5, 6, 7, 9, 13, 15) or 32 <= op <= 43: w &= 0xffff0000
        out += struct.pack('<I', w)
    return bytes(out)


def locate(f, final, patches):
    a, b = normalize(f[0x800:]), normalize(final[0x800:])
    base_a = struct.unpack_from('<I', f, 0x18)[0]
    base_b = struct.unpack_from('<I', final, 0x18)[0]
    rows = []
    for address, _, _ in patches:
        offset = address - base_a
        if not 0 <= offset < len(a): raise ValueError('hook outside F executable')
        # Includes adjacent instructions on both sides; data tables can fail.
        lo, hi = max(0, offset-32), min(len(a), offset+64)
        pattern = a[lo:hi]
        hits = []; pos = 0
        while (pos := b.find(pattern, pos)) >= 0:
            if pos % 4 == 0: hits.append(base_b+pos+offset-lo)
            pos += 1
        rows.append({'f_hook': hex(address), 'candidate_addresses': [hex(x) for x in hits],
                     'window_bytes': hi-lo, 'reviewed': False})
    return {'f_exe_sha256': hashlib.sha256(f).hexdigest(),
            'final_exe_sha256': hashlib.sha256(final).hexdigest(),
            'method': 'masked 24-instruction neighborhood; immediates masked, not a relocation proof',
            'patch_emitted': False, 'rows': rows}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for x in ('f-exe','final-exe','f-build','out'): p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args()
    r=locate(a.f_exe.read_bytes(),a.final_exe.read_bytes(),json.loads(a.f_build.read_text())['contract']['patches'])
    a.out.write_text(json.dumps(r,indent=2)+'\n')
