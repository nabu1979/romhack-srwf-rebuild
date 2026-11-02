#!/usr/bin/env python3
"""Verify the short SS music/weapon-resource blocks against the PS override table."""
import argparse, hashlib, json, re, struct
from pathlib import Path
from inspect_f_soundtest_titles import IDENTITIES, unpack_tsr

def inspect(ps, ss, tsr):
    for key, data in [('ps_exe', ps), ('ss_exe', ss), ('ss_tsr', tsr)]:
        if hashlib.sha256(data).hexdigest() != IDENTITIES[key]:
            raise ValueError('input identity: '+key)
    # SS opcode68/sub29 reads a 15-bit resource index from its next two bytes.
    assert struct.unpack_from('>I', ss, 0xae1bc+0x68*4)[0] == 0x0604416c
    assert struct.unpack_from('>I', ss, 0xb0848+0x29*4)[0] == 0x06041f90
    assert struct.unpack_from('>H', ss, 0x3df9a)[0] == 0xe87f
    pattern = re.compile(rb'\x16\x00(.)\x00\x07\x16\x03\x5e\x16\x01\x16\x02\x5d\x09\x5e\x68\x29(..)', re.S)
    resource = unpack_tsr(tsr)
    rows = [dict(tsr_offset=m.start(), ss_record=m[1][0], weapon_resource=int.from_bytes(m[2], 'big')&0x7fff) for m in pattern.finditer(resource)]
    ps_table = dict(struct.unpack_from('<HH', ps, 0x8012cb60-0x80010000+0x800+i*4) for i in range(19))
    compared = [r for r in rows if r['weapon_resource'] in ps_table]
    if len(compared) != 18 or any(ps_table[r['weapon_resource']] != r['ss_record'] for r in compared):
        raise ValueError('weapon cue neighbourhood differs')
    chosen = [r for r in compared if r['weapon_resource'] == 0x76]
    if chosen != [dict(tsr_offset=0x7086, ss_record=61, weapon_resource=0x76)]:
        raise ValueError('target weapon cue differs')
    return dict(schema='f-weapon-cue-v1', inputs_sha256={k:IDENTITIES[k] for k in ('ps_exe','ss_exe','ss_tsr')},
                sound_test=59, ps_archive=67, logical_cue=61, ss_record=61,
                matched_weapon_resources=compared,
                limits=['Correspondence by native weapon override and SS music/weapon-resource script context.',
                        'Not an audio-fidelity or battle-runtime acceptance.',
                        'The remaining PS override is outside this short SS script pattern.'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('ps-exe','ss-exe','ss-tsr','out'): p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(); result=inspect(a.ps_exe.read_bytes(),a.ss_exe.read_bytes(),a.ss_tsr.read_bytes())
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(result['sound_test'],result['ps_archive'],result['ss_record'])

if __name__=='__main__': main()
