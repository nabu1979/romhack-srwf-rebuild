#!/usr/bin/env python3
"""Authenticate Final diagnostic code/hooks and read battle VM receipts."""
import argparse,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import inspect,read_state

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('state','build','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();m=json.loads(a.build.read_text());raw=a.state.read_bytes();_,ram=read_state(raw);image=(a.build.parent/'skip.bin').read_bytes()
    if hashlib.sha256(image).hexdigest()!=m['sha256']:raise ValueError('component identity')
    for lo,hi in m['code_ranges']:
        if ram[lo-0x80000000:hi-0x80000000]!=image[lo-m['base']:hi-m['base']]:raise ValueError('live code')
    for address,_,after in m['patches']:
        if struct.unpack_from('<I',ram,address-0x80000000)[0]!=after:raise ValueError('live hook')
    result=inspect(raw,m)
    def word(a):return struct.unpack_from('<I',ram,a-0x80000000)[0]
    result['renderer']=dict(callback=word(0x80159fdc),signal=word(0x801516cc),pending=ram[0x1518d0])
    result['vm_operand']=word(0x80147900);result['vm_depth']=word(0x80147920)
    result['vm_stack']=[word(0x8014fe80+4*i) for i in range(min(result['vm_depth'],16))]
    result['all_code_matches']=result['all_hooks_match']=True
    result['limits']=['Diagnostic state only, no cold boot or MAP result display acceptance.']
    a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
