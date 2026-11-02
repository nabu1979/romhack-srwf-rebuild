#!/usr/bin/env python3
"""Read finite SLIM01 cold-boot/UI receipts; never modify a running game."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from inspect_f_skip_media_state import inspect_media
from inspect_f_skip_state import read_state
from inspect_duckstation_spu92 import inspect as inspect_spu
import inspect_main_ticks_stage13 as status


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('media','music-build','states','out'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();core=(a.media/'FCORE.bound.BIN').read_bytes()
    media=json.loads((a.media/'build.json').read_text());mb=a.music_build.read_bytes();music=json.loads(mb)
    status.CORE=hashlib.sha256(core).hexdigest();status.BUILD=hashlib.sha256(mb).hexdigest()
    tracks={1:49,2:53,3:50,4:57,10:5,20:16,37:36,56:61}
    expected={f'slim01-track{n:02}':record for n,record in tracks.items()}
    expected.update({'slim01-native57':None,'slim01-native-end':None,'slim01-back56':61,
                     'slim01-stop':None,'slim01-resume':61})
    rows=[]
    for tag,record in expected.items():
        raw=(a.states/f'stage22-{tag}.private.sav').read_bytes()
        v=inspect_media(raw,core,media,music);s=status.inspect(raw,core,mb);spu=inspect_spu(raw)
        if v['trial_fault'] or v['music']['fault'] or s['bank']['pending_mask'] or s['bank']['faults'] or s['bank']['producer_fault'] or s['native']['queue_count'] or s['native']['load_stage']:
            raise ValueError('unsettled or faulted state: '+tag)
        audible=[voice for voice in spu['voices'] if voice['phase'] and (voice['left'] or voice['right'])]
        if record is not None and (v['music']['record']!=record or not v['music']['bound'] or not audible):
            raise ValueError('expected active custom track: '+tag)
        if tag=='slim01-native57' and (len(audible)!=1 or audible[0]['pitch']!=2048 or v['music']['bound']):
            raise ValueError('native one-shot transition')
        if tag=='slim01-native-end' and (audible or v['music']['bound']):
            raise ValueError('expected silence: '+tag)
        # SoundSelect's square requests a volume fade; it does not close the
        # custom bank. The retained binding is intentional and unchanged.
        volume=None
        if tag in ('slim01-stop','slim01-resume'):
            _,ram=read_state(raw)
            owner=struct.unpack_from('<i',ram,music['symbols']['active_owner']-0x80000000)[0]
            if not 0<=owner<5:raise ValueError('retained owner')
            context=struct.unpack_from('<I',ram,0x1501f8+owner*4)[0]
            if not 0x80010000<=context<=0x801fff00:raise ValueError('native context')
            volume=struct.unpack_from('<2H',ram,context-0x80000000+0x5c)
            if tag=='slim01-stop' and (audible or volume!=(0,0)):raise ValueError('fade did not silence custom track')
            if tag=='slim01-resume' and volume!=(127,127):raise ValueError('replay volume')
        rows.append(dict(tag=tag,state_sha256=v['state_sha256'],code_ranges_match=v['live_code_ranges_match'],
            native_hooks_match=v['all_skip_hooks_match'],music=v['music'],bank=s['bank'],native=s['native'],
            audible_voices=len(audible),native_master_volume=volume))
    result=dict(schema='srwf-f-slim01-runtime-v1',conditions=dict(emulator='normal DuckStation',ram_mib=8,cpu_percent=100,
                old_state_used=False,entry='cold boot -> title -> options -> SoundSelect'),
                core_sha256=status.CORE,raw_sha256=media['image_sha256'],rows=rows,
                limits=['Finite snapshots, not continuous audio, listening acceptance or campaign coverage.',
                        'No speed improvement or reduced real-world failure rate measured.'])
    a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(verified=len(rows),tracks=list(tracks))))

if __name__=='__main__':main()
