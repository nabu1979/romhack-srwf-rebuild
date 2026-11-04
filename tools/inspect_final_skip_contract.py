#!/usr/bin/env python3
"""Check Final's battle VM boundaries against F; emit metadata, never patches.
The local script/handler correspondence is not gameplay or display validation.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from locate_final_hook_candidates import normalize
from map_final_native_addresses import map_addresses
F_SHA='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
FINAL_SHA='94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('f','final','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();f=a.f.read_bytes();g=a.final.read_bytes()
    if hashlib.sha256(f).hexdigest()!=F_SHA or hashlib.sha256(g).hexdigest()!=FINAL_SHA:raise ValueError('original executable identity')
    def at(data,address,size):
        off=address-0x80010000+2048
        if off<2048 or off+size>len(data):raise ValueError('executable bounds')
        return data[off:off+size]
    pairs=[('player',0x80069bc4,0x8006c68c,0x8012a44c),('enemy',0x80068ea4,0x8006b96c,0x8012a424),('condition',0x800c1354,0x800c4b30,0x8012e6f4),('calculation',0x800940d8,0x800972ac,0x8012e2cc),('commit',0x800957a8,0x8009897c,0x8012e2d0)]
    handlers=[]
    for name,old,new,slot in pairs:
        if normalize(at(f,old,64))!=normalize(at(g,new,64)):raise ValueError('handler entry '+name)
        if struct.unpack('<I',at(g,slot,4))[0]!=new:raise ValueError('handler table '+name)
        handlers.append(dict(name=name,f_entry=hex(old),final_entry=hex(new),final_table_slot=hex(slot),entry_sha256=hashlib.sha256(at(g,new,64)).hexdigest()))
    roots=[bytearray(at(f,0x8001189d,96)),bytearray(at(g,0x800118e9,96))]
    for b in roots:b[5:7]=b'\0\0'
    if roots[0]!=roots[1]:raise ValueError('confirmation root except changed relative branch')
    returns=[]
    for old,new in [(0x80010f58,0x80010ff3),(0x80011040,0x800110db),(0x800174ad,0x80017140)]:
        size=5 if old==0x800174ad else 3
        for data,ret,target in [(f,old,0x8001189d),(g,new,0x800118e9)]:
            call=at(data,ret-size,size)
            if call[0]!=(6 if size==5 else 5) or ret-size+1+int.from_bytes(call[1:],'little',signed=True)!=target:raise ValueError('confirmation caller')
        returns.append(dict(f_return=hex(old),final_return=hex(new)))
    for old,new,size in [(0x80011ac3,0x80011b0f,32),(0x80011a4e,0x80011a9a,32)]:
        if at(f,old-4,size+4)!=at(g,new-4,size+4):raise ValueError('input operand neighborhood')
    pattern=bytes.fromhex('8904d0020100f0000d00910200')
    if at(f,0x80011b50,len(pattern))!=pattern or at(g,0x80011b8b,len(pattern))!=pattern:raise ValueError('calculate/condition/branch script')
    if at(g,0x80011c21,2)!=b'\x89\x05':raise ValueError('commit script')
    # Both scripts call a common post-animation block with an unchanged offset.
    if at(f,0x80011b88,3)!=at(g,0x80011bc3,3):raise ValueError('commit caller')
    globals_=map_addresses(f,g,{0x801451c4,0x801451d0,0x801453b0,0x80145400,0x80145410,0x80145418,0x80145498,0x801454a2,0x8014564a,0x8014564c,0x8014771c,0x801479c8,0x8014a3c8})
    if not all(r['resolved'] for r in globals_['rows']):raise ValueError('ambiguous VM global')
    for row in globals_['rows']:
        row['evidence_count']=len(row['evidence'])
        row['evidence']=row['evidence'][:8]
    result=dict(f_sha256=F_SHA,final_sha256=FINAL_SHA,handlers=handlers,globals=globals_['rows'],confirmation_returns=returns,script=dict(root='0x800118e9',player_operand='0x80011b0f',enemy_operand='0x80011a9a',calculation='0x80011b8b',condition_operand='0x80011b8e',animation_branch='0x80011b91',merge='0x80011ba0',commit_operand='0x80011c22',commit_parent_return='0x80011bc6'),patch_emitted=False,limits=['Member layouts and actual VM ownership require Final battle captures.','MAP_EFF and MAP_BANK differ from F; do not copy the F display payload.','No animation bypass or gameplay changes emitted by this inspector.'])
    a.out.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
