#!/usr/bin/env python3
"""Bounded inspection of F's extra sound-test cues. Publishes no game bytes."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from inspect_f_soundtest_titles import IDENTITIES, unpack_tsr


def inspect(ps, ss, tsr):
    for key, data in (('ps_exe', ps), ('ss_exe', ss), ('ss_tsr', tsr)):
        if hashlib.sha256(data).hexdigest() != IDENTITIES[key]:
            raise ValueError('wrong input: ' + key)
    def po(address):
        return address - 0x80010000 + 0x800
    def pw(address):
        return struct.unpack_from('<I', ps, po(address))[0]
    resource = unpack_tsr(tsr)
    # PS script opcode 60/sub0 -> request handler; cue48 -> archive44.
    assert pw(0x80127bc0 + 0x60*4) == 0x800e2ddc
    assert pw(0x8012cae0) == 0x800e2e20
    assert ps[po(0x80016d19):po(0x80016d1e)] == bytes([0x60,0,48,88,1])
    lookup = ps[po(0x80127164):po(0x80127164)+80]
    assert lookup[48] == 44
    # SS interpreter opcode16/sub0 -> load request. Startup script requests48.
    assert struct.unpack_from('>I', ss, 0xae1bc+0x16*4)[0] == 0x060189d0
    assert struct.unpack_from('>I', ss, 0x149f4)[0] == 0x060b26cc
    assert struct.unpack_from('>I', ss, 0xae6cc)[0] == 0x060181b4
    assert resource[0x8e3d:0x8e48] == bytes([0x16,0,48,0,7,0x16,3,94,0x16,1,5])
    # Native SS audio initialization stores48 as its initial saved requests.
    assert struct.unpack_from('>H', ss, 0x1cf6)[0] == 0xe330
    pairs = [(55,48,44),(56,66,55),(57,67,56),(58,68,57),(59,61,67),(60,78,68)]
    assert all(lookup[c] == a for _,c,a in pairs)
    rows = []
    for no, cue, archive in pairs:
        rows.append(dict(sound_test=no, logical_cue=cue, ps_archive=archive,
                         ss_record=48 if no == 55 else None,
                         status='same_startup_cue_candidate' if no == 55 else 'unresolved'))
    # Weapon override 0x76 ->61 exists independently of sound-test extension.
    weapon_rows = [struct.unpack_from('<HH', ps, po(0x8012cb60)+4*i) for i in range(19)]
    assert (0x76,61) in weapon_rows
    return dict(schema='f-extra-cues-v1', inputs_sha256={k:IDENTITIES[k] for k in ('ps_exe','ss_exe','ss_tsr')},
                startup=dict(ps_script_pc='0x80016d19', ps_handler='0x800e2e20',
                             ss_tsr_offset='0x8e3d', ss_handler='0x060181b4',
                             ss_initial_request_store='0x06005cf6', logical_cue=48),
                rows=rows, weapon_override=dict(weapon=0x76,logical_cue=61,ps_archive=67),
                limits=['Startup correspondence is by request and context, not melody identity or audio acceptance.',
                        'The six entries were added by the project, not original named sound-test tracks.',
                        'No.59 has a native weapon override; do not declare all extra entries unused.',
                        'Unknown correspondences remain unknown; missing phrase matches do not prove SS absence.'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('ps-exe','ss-exe','ss-tsr','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    result=inspect(a.ps_exe.read_bytes(),a.ss_exe.read_bytes(),a.ss_tsr.read_bytes())
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['rows']))


if __name__=='__main__':
    main()
