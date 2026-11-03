#!/usr/bin/env python3
"""Hash-pinned Final menu correspondence; emit metadata, never source assets."""
import argparse, hashlib, json
from pathlib import Path
from inspect_f_soundtest_titles import relative, title, unpack_tsr
from inspect_f_skip_state import read_state

def digest(b): return hashlib.sha256(b).hexdigest()

def inspect(ps, ss, tsr, state):
    if digest(ps) != '94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc':
        raise ValueError('Final PS executable identity')
    if digest(ss) != 'b0d2c1b597ebd4d792383a0f9708fc79a360d41c18e1c731665c31c3acbdb3ac':
        raise ValueError('Final SS executable identity')
    _, ram = read_state(state)
    # Original menu table must still be resident in this ordinary boot capture.
    menu = 0x11f740
    ram_menu = menu - 0x800 + 0x10000
    if ram[ram_menu:ram_menu+124] != ps[menu:menu+124]:
        raise ValueError('live original menu mismatch')
    if ps[menu+120:menu+122] != b'\xff\xff': raise ValueError('menu end')
    resource = unpack_tsr(tsr)
    st = relative(resource,relative(resource,0,23,'>'),36,'>')
    rows=[]
    for i in range(60):
        cue,label=ps[menu+2*i:menu+2*i+2]
        if label != 88+i: raise ValueError('label sequence')
        record=ss[0x42cf0+i]
        if record>=65: raise ValueError('record range')
        pt=title(ram,relative(ram,0x1f477,label,'<'))
        tt=title(resource,relative(resource,st,label,'>'))
        rows.append(dict(sound_test=i+1,logical_cue=cue,ps_archive=ps[0x119d68+cue],
                         ss_record=record,label=label,title_equal=pt==tt,
                         ps_title_sha256=digest(pt),ss_title_sha256=digest(tt)))
    return dict(ps_exe_sha256=digest(ps),ss_exe_sha256=digest(ss),ss_tsr_sha256=digest(tsr),
                state_sha256=digest(state),ps_menu_ram=hex(ram_menu),ps_archive_table_ram='0x80129568',
                ss_menu_file_offset='0x42cf0',ps_title_table_ram='0x8001f477',rows=rows,
                limits=['Static table and live title comparison, not modified BGM playback.',
                        'SS copy60 at file 0x42d34 and selection at 0x42d78..0x42d9a reviewed.',
                        'Different titles must retain an explicit version-pair decision.'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('ps-exe','ss-exe','ss-tsr','state','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();r=inspect(a.ps_exe.read_bytes(),a.ss_exe.read_bytes(),a.ss_tsr.read_bytes(),a.state.read_bytes())
    a.out.write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({'matched':sum(x['title_equal'] for x in r['rows']),'different':[x['sound_test'] for x in r['rows'] if not x['title_equal']]}))
