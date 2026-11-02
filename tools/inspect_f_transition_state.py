#!/usr/bin/env python3
"""Read authenticated F skip-media transition clocks, CD requests and bank leases."""
import argparse, json, struct
from pathlib import Path
from inspect_f_skip_media_state import inspect_media
from inspect_f_skip_state import read_state

def inspect_transition(raw, core, media, music):
    result = inspect_media(raw, core, media, music)
    _, ram = read_state(raw)
    def at(address, fmt='<I'):
        offset=address-0x80000000
        if not 0<=offset<=len(ram)-struct.calcsize(fmt):raise ValueError('RAM bounds')
        return struct.unpack_from(fmt,ram,offset)
    symbols=music['symbols']
    posted,taken,peak=at(symbols['srwf_main_ticks'],'<3I')
    result['main_ticks']=dict(posted=posted,taken=taken,pending=(posted-taken)&0xffffffff,peak=peak)
    result['queue_wait']=dict(zip(('since','expirations','armed','expired'),at(symbols['srwf_queue_gate'],'<2I2B')))
    result['bank']=dict(zip(('pending_mask','poison_mask','flush_serial','polls','free_calls','completed','faults'),at(symbols['rbg_diagnostics'],'<7I')))
    # stage22 MIPS ABI: 16 rbg_entry records, sizeof=520; next symbol pins extent.
    if symbols['rbg_io_state']-symbols['rbg_banks']!=16*520:raise ValueError('bank layout changed')
    result['pending_banks']=[]
    for bank in range(16):
        a=symbols['rbg_banks']+520*bank
        flags=at(a+508,'<5B')
        if not flags[0]:continue
        saved_address,saved_header,mask=at(a,'<3I')
        active=at(0x801512a8+bank,'<B')[0]
        address=at(0x80151308+4*bank)[0];header=at(0x801511e8+4*bank)[0]
        result['pending_banks'].append(dict(bank=bank,saved_address=saved_address,saved_header=saved_header,voice_mask=mask,
            flags=dict(zip(('pending','baseline','ready','attempted','failed'),flags)),
            native_active=active,native_address=address,native_header=header,
            identity_matches=active==1 and address==saved_address and header==saved_header))
    result['cd']=dict(zip(('requested_sectors','destination','write_pointer','mode','words_per_sector','remaining_or_error','last_activity_vsync','started_vsync','next_expected_lba'),at(0x8012efc4,'<9I')))
    n=result['cd']['remaining_or_error']
    result['cd']['remaining_or_error']=n if n<0x80000000 else n-0x100000000
    result['load_slots']=[dict(slot=i,words=at(0x801467d0+36*i,'<9I')) for i in range(8)]
    if 'f_fresh_ticks' in media['skip']['symbols']:
        result['fresh_ticks']=dict(zip(('calls','expired_physical_ticks','largest_debt'),at(media['skip']['symbols']['f_fresh_ticks'],'<3I')))
    if 'f_song_ticks' in media['skip']['symbols']:
        result['song_clock']=dict(zip(('calls','pre_start_ticks','largest_debt','starts'),at(media['skip']['symbols']['f_song_ticks'],'<4I')))
        result['song_clock']['start_pending']=at(media['skip']['symbols']['f_song_start'])[0]
    result['limits'] += [
        'Queue peak includes idle and startup; only a timed trace locates its effect on a new song.',
        'CD error and slot snapshots do not by themselves prove a missing portrait or retry cause.',
        'A stale bank identity is reported, never treated as permission to free or reuse resources.']
    if 'f_main_yield' in media['skip']['symbols']:
        result['main_yield']=dict(zip(('served','exclusion_guards','largest_debt','busy','last_frame'),at(media['skip']['symbols']['f_main_yield'],'<5I')))
    if 'f_prologue' in media['skip']['symbols']:
        result['prologue']=dict(zip(('callback_visits','extra_updates'),at(media['skip']['symbols']['f_prologue'],'<2I')))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('state','core','media-build','music-build'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(inspect_transition(args.state.read_bytes(),args.core.read_bytes(),json.loads(args.media_build.read_text()),json.loads(args.music_build.read_text())),indent=2))

if __name__=='__main__':main()
