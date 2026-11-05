#!/usr/bin/env python3
"""Resolve the 35 baseline audio hooks against pinned Final native instructions.
Sound-test changes are excluded. This plan is for native pass-through diagnostics,
not approval of the old F score scheduler for Final distribution.
"""
import argparse, hashlib, json, struct
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'exe', 'bindings', 'candidates', 'out'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument("--clock",action="store_true")
    p.add_argument("--blocking-io",action="store_true")
    p.add_argument("--portrait",action="store_true")
    p.add_argument("--battle-skip",action="store_true",help="Final guarded battle skip with MAP result display")
    p.add_argument("--prologue",action="store_true",help="Final R1 local prologue fast forward")
    a = p.parse_args()
    if (a.blocking_io or a.portrait or a.battle_skip or a.prologue) and not a.clock:raise ValueError("blocking IO requires clock")
    exe = a.exe.read_bytes()
    identity = hashlib.sha256(exe).hexdigest()
    if identity != '94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc':
        raise ValueError('Final executable identity')
    bindings = {int(k,16):int(v,16) for k,v in json.loads(a.bindings.read_text()).items()}
    candidates = {int(r['f_hook'],16):[int(x,16) for x in r['candidate_addresses']]
                  for r in json.loads(a.candidates.read_text())['rows']}
    # Final inserts three calls before this stop branch. The volume/stop/close
    # sequence itself is unchanged; a 96-byte whole-neighborhood match fails.
    reviewed = {0x80054dc8:0x80057698, 0x80054dd4:0x800576a4}
    def word(address):
        return struct.unpack_from('<I', exe, address-0x80010000+0x800)[0]
    if [word(x) for x in range(0x80057694,0x800576b8,4)] != [
        0x00002821,0x0c04030b,0x00a03021,0x8604014c,0x0c0401af,
        0,0x8604014c,0x0c03f036,0]:
        raise ValueError('Final stop branch operand contract')
    # Displaced instruction pairs are replayed by the Final resident assembly.
    displaced = {0x800fabb0:0x3c018015,0x800fabb4:0xac203b84,
                 0x800ff4c0:0x03e00008,0x800ff4c4:0x316200ff,
                 0x800fef70:0x02401021,0x800fef74:0x8fbf0144,
                 0x80054308:0x27bdffe8,0x8005430c:0x3c028015}
    rows = []
    for r in json.loads(a.baseline.read_text())['scalar_patches']:
        if r['symbol'] == 'soundselect':
            continue
        old = r['address']; hits = candidates[old]
        address = reviewed.get(old)
        if address is None:
            if len(hits) != 1: raise ValueError('ambiguous hook '+hex(old))
            address = hits[0]
        expected = displaced.get(old)
        if r['preimage'] >> 26 == 3:
            target = 0x80000000 | ((r['preimage'] & 0x3ffffff) << 2)
            expected = 0x0c000000 | ((bindings[target] >> 2) & 0x3ffffff)
        if expected is None or word(address) != expected:
            raise ValueError('native preimage '+hex(address))
        if 'delay' in r and word(address+4) != r['delay']:
            raise ValueError('delay argument contract '+hex(address))
        rows.append(dict(address=address, preimage=expected, symbol=r['symbol'],
                         kind='zero' if r['replacement']==0 else
                         'call' if r['replacement']>>26==3 else 'jump',
                         delay=word(address+4), f_address=old))
    if len(rows) != 35 or len({r['address'] for r in rows}) != 35:
        raise ValueError('audio hook coverage')
    if a.clock:
        for address,words,name in [(0x80107740,(0x3c028013,0x8c42ff6c),'final_main_wait'),(0x80113a40,(0x240a00a0,0x01400008),'f_memcpy'),(0x80113a50,(0x240a00a0,0x01400008),'f_memset')]:
            if tuple(word(address+4*i) for i in range(2))!=words:raise ValueError('clock/memory preimage')
            rows.extend([dict(address=address,preimage=words[0],symbol=name,kind='jump'),dict(address=address+4,preimage=words[1],symbol='displaced_delay',kind='zero')])
    if a.blocking_io:
        for address,expected,name,kind in [(0x800faf34,0x0c01a379,'final_movie_play','call'),(0x80058dc8,0x27bdffc0,'final_directory_silent','jump'),(0x80058dcc,0x00803021,'displaced_delay','zero'),(0x8012a484,0x8006d460,'final_save_silent','pointer')]:
            if word(address)!=expected:raise ValueError('blocking IO preimage')
            rows.append(dict(address=address,preimage=expected,symbol=name,kind=kind))
        if word(0x800faf38)!=0x30a50080:raise ValueError('movie skippable argument')
    if a.portrait:
        for address,expected,name,kind in [(0x800760fc,0x27bdffc8,'f_portrait_request','jump'),(0x80076100,0xafb00018,'displaced_delay','zero'),(0x8012a454,0x8006cb58,'f_portrait_finish','pointer')]:
            if word(address)!=expected:raise ValueError('portrait preimage')
            rows.append(dict(address=address,preimage=expected,symbol=name,kind=kind))
    if a.battle_skip:
        for address,expected,name in [(0x8012a44c,0x8006c68c,'player'),(0x8012a424,0x8006b96c,'enemy'),(0x8012e6f4,0x800c4b30,'condition'),(0x8012e2cc,0x800972ac,'calculation'),(0x8012e2d0,0x8009897c,'commit')]:
            if word(address)!=expected:raise ValueError('battle VM handler preimage')
            rows.append(dict(address=address,preimage=expected,symbol='f_skip_'+name,kind='pointer'))
    if a.prologue:
        if word(0x800f4a64)!=0x0c03d5d5 or word(0x800f4a68)!=0:raise ValueError('prologue final visual update')
        rows.append(dict(address=0x800f4a64,preimage=0x0c03d5d5,symbol='f_prologue_update',kind='call'))
    a.out.write_text(json.dumps(dict(exe_sha256=identity, hooks=rows,
        purpose='audio connection diagnostic',final_clock=a.clock,final_blocking_io=a.blocking_io,final_portrait=a.portrait,final_prologue=a.prologue,final_battle_skip=a.battle_skip,
        limits=['No Final BGM index or asset replacement.',
                'Optional adapters require separate runtime acceptance.']),indent=2)+'\n')

if __name__ == '__main__': main()
