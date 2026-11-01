#!/usr/bin/env python3
"""Authenticate a skip candidate's live code/hooks and read bounded receipts."""
import argparse, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import inspect, read_state

def inspect_media(raw, core, media, music):
    if hashlib.sha256(core).hexdigest() != media['combined_core_sha256']:
        raise ValueError('combined core identity')
    _, ram = read_state(raw)
    def at(address, fmt='<I'):
        offset = address - 0x80000000
        if not 0 <= offset <= len(ram) - struct.calcsize(fmt):
            raise ValueError('RAM bounds')
        return struct.unpack_from(fmt, ram, offset)
    for low, high in media['contract']['code_ranges']:
        if not 0x80200000 <= low < high <= 0x80200000 + len(core):
            raise ValueError('code range bounds')
        if ram[low-0x80000000:high-0x80000000] != core[low-0x80200000:high-0x80200000]:
            raise ValueError('live executable code mismatch')
    skip = media['skip']
    for address, _, after in media['contract']['patches']:
        if at(address)[0] != after:
            raise ValueError('live native hook mismatch')
    for offset, _, name in skip['patches']:
        if at(0x80000000 + offset)[0] != skip['symbols'][name]:
            raise ValueError('live skip hook mismatch')
    for address, _, after in media['resident_patches']:
        if at(address)[0] != after:
            raise ValueError('live card gate mismatch')
    for address, _, after in skip.get('portrait_patches',[]):
        if at(address)[0] != after:
            raise ValueError('live portrait hook mismatch')
    result = inspect(raw, skip)
    symbols = music['symbols']
    result.update(live_code_ranges_match=True, all_skip_hooks_match=True,
                  card_gate=dict(zip(('calls', 'deferred'), at(skip['symbols']['f_card_gate'], '<2I'))),
                  card_info_state=at(0x80145354)[0],
                  music=dict(zip(('ticks','source_steps','at_sample','source_fraction','event_budget',
                                  'record','quality','initialized','bound','busy','fault'),
                                 at(symbols['status'], '<7I4B'))),
                  trial_fault=at(symbols['trial_fault'])[0])
    if skip.get('portrait_reuse'):
        result['portrait']=dict(zip(('reuse_window','requests','retained','forwarded'),at(skip['symbols']['f_portrait'],'<4I')))
    result['limits'] = [
        'A receipt is a bounded observation, not a campaign-wide correctness proof.',
        'Code and hooks match the supplied hash-identified build; mutable data and all other RAM are not authenticated.',
        'The stage22 music status ABI is required; remeasure offsets for other ABIs.',
        'CPU PC is an interrupt-time snapshot, not a timing profile.']
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('state', 'core', 'media-build', 'music-build'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(inspect_media(args.state.read_bytes(), args.core.read_bytes(),
                                  json.loads(args.media_build.read_text()),
                                  json.loads(args.music_build.read_text())), indent=2))

if __name__ == '__main__': main()
