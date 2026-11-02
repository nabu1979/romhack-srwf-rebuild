#!/usr/bin/env python3
"""Hash-pinned F startup/SE inventory; emits metadata, never asset or note bytes.

A census cannot identify a melody or prove that a source is absent. SE.BIN uses
12-byte records and multiple sequences, unlike BGM.BIN's 16-byte records.
"""
import argparse
import collections
import hashlib
import json
import struct
from pathlib import Path
from inspect_f_soundtest_titles import IDENTITIES
from ss_analysis_sequences import parse_stream

SE_SHA = 'd24e030e15859e99f733d3926789aeeb3c03ccb1bc34234c4a00153b9bdfb5e5'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def census(raw):
    if sha(raw) != SE_SHA:
        raise ValueError('SE.BIN identity mismatch')
    table_end = struct.unpack_from('>I', raw)[0]
    if table_end != 256 * 12:
        raise ValueError('SE record table geometry')
    rows = []
    empty = []
    for record in range(256):
        tone, sequence, end = struct.unpack_from('>3I', raw, record * 12)
        if not table_end <= tone <= sequence <= end <= len(raw):
            raise ValueError('SE record extent')
        if sequence == end:
            empty.append(record)
            continue
        count = struct.unpack_from('>H', raw, sequence)[0]
        if not 0 < count <= 256 or sequence + 2 + count * 4 > end:
            raise ValueError('SE sequence table extent')
        starts = [sequence + struct.unpack_from('>I', raw, sequence + 2 + 4*i)[0]
                  for i in range(count)]
        if any(not sequence + 2 + count * 4 <= p < end for p in starts):
            raise ValueError('SE sequence pointer')
        for song, base in enumerate(starts):
            bound = min([p for p in starts if p > base] + [end])
            ppqn, tempos, normal, loop = struct.unpack_from('>4H', raw, base)
            if ppqn == 0 or normal != 8 + tempos * 8 or base + normal >= bound:
                raise ValueError('SE sequence header')
            parsed = parse_stream(raw, base + normal, bound)
            if not parsed['status'].startswith('validated'):
                raise ValueError(f'unsupported SE {record}/{song}: {parsed.get("error")}')
            notes = parsed['notes']
            rows.append(dict(record=record, sequence=song, ppqn=ppqn,
                             status=parsed['status'], notes=len(notes),
                             channels=len({n['channel'] for n in notes}),
                             last_event_tick=parsed['end_tick'],
                             last_gate_tick=max((n['tick'] + n['duration'] for n in notes), default=0),
                             sequence_sha256=sha(raw[base:bound])))
    return dict(records=256, sequences=len(rows), empty_sequence_records=empty,
                statuses=dict(collections.Counter(x['status'] for x in rows)),
                sequence_metadata_sha256=sha(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()),
                multichannel_long_gate_candidates=[x for x in rows if x['channels'] >= 4 and x['last_gate_tick'] >= 2000],
                limits=['Gate duration excludes release and sample decay.',
                        'Counts and hashes do not identify songs or establish absence.'])


def startup(exe, tsr):
    if sha(exe) != IDENTITIES['ss_exe'] or sha(tsr) != '1552088421cc77141356bc79710031c8d6469bfb1c25a7b3977723050fd57994':
        raise ValueError('startup source identity mismatch')
    def word(address):
        return struct.unpack_from('>I', exe, address - 0x06004000)[0]
    if word(0x060b21bc + 0x16*4) != 0x060189d0:
        raise ValueError('BGM opcode dispatcher')
    if word(0x060b26cc) != 0x060181b4:
        raise ValueError('BGM load handler')
    if word(0x060b21bc + 4*4) != 0x0601796c:
        raise ValueError('script return handler')
    if tsr[0x8e3d:0x8e42] != bytes([0x16, 0, 48, 0, 7]):
        raise ValueError('startup BGM request')
    if tsr[0x8e62] != 4 or tsr[0x8e63:0x8e6b] != bytes([0x81, 0x12, 0, 0x46, 0x81, 0x0d, 0x45, 1]):
        raise ValueError('routine boundary or title resource loads')
    if tsr[0x8e6b:0x8e70] != bytes([0x16, 0, 49, 0, 7]):
        raise ValueError('title BGM request')
    if word(0x060b543c + 0x0d*4) != 0x060732d4 or word(0x060b543c + 0x12*4) != 0x060737c8:
        raise ValueError('title resource handler')
    return dict(bgm_requests=[dict(offset='0x8e3d', record=48), dict(offset='0x8e6b', record=49)],
                routine_return_offset='0x8e62', return_handler='0x0601796c',
                title_resource_handler_addresses=['0x060737c8', '0x060732d4'],
                previous_record_correction='0x8e69 is an image-resource parameter, not a BGM request.',
                limits=['These routines do not establish complete startup execution order.',
                        'Record49 is the known title theme; this does not map PS archive68 to record49.',
                        'No full Saturn game execution or audio-identity acceptance is claimed.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('ss-exe', 'tsr-unpacked', 'se', 'out'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    exe, tsr, se = (a.ss_exe.read_bytes(), a.tsr_unpacked.read_bytes(), a.se.read_bytes())
    result = dict(schema='f-startup-source-inventory-v1',
                  inputs_sha256=dict(ss_exe=sha(exe), tsr_unpacked=sha(tsr), se=sha(se)),
                  startup=startup(exe, tsr), se=census(se),
                  disposition='PS_ARCHIVE68_SOURCE_UNRESOLVED')
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(startup=result['startup'], sequences=result['se']['sequences'],
                          statuses=result['se']['statuses'])))


if __name__ == '__main__':
    main()
