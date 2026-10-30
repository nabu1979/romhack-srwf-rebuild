#!/usr/bin/env python3
"""Build asset-free-described private SRHP plans from the source image contract.
No game bytes are embedded here. Generated plans contain source register words
and therefore must remain private. Does not execute anything or edit originals.
"""
import argparse,json,pathlib,struct

def build(root, dry=False, probe=False):
    contract=json.loads((root/'contract.json').read_text())
    ram=(root/'initial_image.bin').read_bytes()
    if len(ram)!=524288: raise ValueError('RAM size')
    dsp=next(x for x in contract['copies'] if x['name']=='dsp_program0')
    fx=ram[dsp['address']:dsp['address']+dsp['bytes']]
    if len(fx)!=0x540: raise ValueError('DSP format')
    records=[]; seen=set()
    def add(kind,addr,data=b''):
        if kind==3:
            if addr in seen:return
            seen.add(addr)
        records.append(struct.pack('<III',kind,addr,len(data))+data)
    add(5,0x8832) # Source driver DSP request countdown high byte.
    # Positive barrier: all uploaded coefficients, addresses, instructions.
    for source,base,count in [(0x40,0x100700,64),(0xc0,0x100780,32),(0x140,0x100800,512)]:
        for i in range(count): add(7,base+2*i,fx[source+2*i:source+2*i+2])
    # Explicit bank0-only profile. Command88 overwrites returns0..4; return5
    # stays at original bank0 mixer0's sixth byte (not universally Mio's EF).
    if contract['common_se0_loaded']:raise ValueError('bank0-only family reference required')
    tone=next(x for x in contract['copies'] if x['name']=='tone_bank0')
    base=tone['address'];mix=struct.unpack_from('>H',ram,base)[0]
    if not 8<=mix or mix+18>tone['bytes']:raise ValueError('original mixer table bounds')
    final_return5=ram[base+mix+5]
    for i,value in enumerate([0xe0,0xe0,0xe0,0xe0,0xe0,final_return5]):add(7,0x100016+32*i,struct.pack('>H',value))
    for addr in [0x8832,0x7f0]+list(range(0x700,0x780,16))+list(range(0x7c0,0x7e0,2)):
        add(3,addr)
    for addr in list(range(0x100700,0x100800,2))+list(range(0x100800,0x100c00,2)):
        add(3,addr)
    for i in range(32):
        add(3,0x803a+i*64)
        if i<16:add(3,0x100016+i*32)
        if probe:
            for off in range(0,0x18,2):add(3,0x100000+i*32+off)
            for off in [2,6,0x3a]:add(3,0x8000+i*64+off)
    if dry:
        for i in range(16):add(6,0x100016+i*32)
    cmd=(root/'start_command.bin').read_bytes()
    if len(cmd)!=16 or cmd.hex()!=contract['start_command']['hex']:raise ValueError('start command mismatch')
    add(2,contract['start_command']['address'],cmd)
    if len(records)>2048:raise ValueError('record limit')
    return b'SRHP'+struct.pack('<II',1,len(records))+b''.join(records)

def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--dry',action='store_true');p.add_argument('--probe',action='store_true');a=p.parse_args()
    if 'private' not in a.root.parts or 'private' not in a.output.parts:raise ValueError('private paths only')
    a.output.write_bytes(build(a.root,a.dry,a.probe))
if __name__=='__main__':main()
