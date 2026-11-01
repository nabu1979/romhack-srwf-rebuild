#!/usr/bin/env python3
"""Reconstruct the paired clock test from the identified private Getter state."""
import argparse,hashlib,json
from pathlib import Path
from inspect_f_bank_lifecycle import inspect
from prepare_f_portrait_candidate import read,write,ramstart,prepare
STATE_SHA='b4503efbbaf6036a2cfd0deb277a4b4b0229233241a00bd6809d4f4eafa5bc7b'
CLEAN_SHA='562155a7afd61e4173a064ba12ee108293f44817abe01610b5998fd25f45d540'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('state','bank-probe','from-package','to-package','music-build','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.state.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=STATE_SHA:raise ValueError('identified Getter state required')
    if a.out.exists() or 'private' not in a.out.resolve().parts:raise ValueError('fresh private output')
    probe=json.loads((a.bank_probe/'build.json').read_text())
    result=inspect(raw,probe,(a.bank_probe/'probe.bin').read_bytes(),
        (a.from_package/'FCORE.bound.BIN').read_bytes(),json.loads((a.from_package/'build.json').read_text()),
        json.loads(a.music_build.read_text()))
    if not all(r['completed'] for r in result['bank_lifecycle']['rows']):raise ValueError('incomplete native trace call')
    header,data=read(a.state);start=ramstart(data)
    for address,before,after in probe['patches']:
        at=start+address-0x80000000
        if data[at:at+8]!=bytes.fromhex(after):raise ValueError('trace preimage')
        data[at:at+8]=bytes.fromhex(before)
    data[start+0x700000:start+0x70f040]=bytes(0xf040)
    a.out.mkdir(parents=True);control=a.out/'control.sav';write(control,header,data)
    if hashlib.sha256(control.read_bytes()).hexdigest()!=CLEAN_SHA:raise ValueError('diagnostic removal identity')
    report=prepare(control,a.from_package,a.to_package,a.music_build,a.out/'candidate.sav',CLEAN_SHA)
    (a.out/'candidate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(control_sha256=CLEAN_SHA,candidate_sha256=report['state_sha256'])))
if __name__=='__main__':main()
