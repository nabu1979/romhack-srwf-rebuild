"""Small self-authored SH2 static formatter; unknown words kept, never executes."""
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
def signed(v,bits):return v-(1<<bits) if v>>(bits-1) else v
for p in range(int(sys.argv[2],0),int(sys.argv[3],0),2):
 w=struct.unpack_from('>H',b,p)[0];n=w>>8&15;m=w>>4&15;lo=w&15;s=f'.word {w:04x}'
 if w>>12==13:
  ptr=((p+4)&~3)+(w&255)*4;s=f'MOV.L @PC[{ptr:05x}]={struct.unpack_from(">I",b,ptr)[0]:08x},R{n}'
 elif w>>12==9:
  ptr=p+4+(w&255)*2;s=f'MOV.W @PC[{ptr:05x}]={struct.unpack_from(">H",b,ptr)[0]:04x},R{n}'
 elif w>>12==14:s=f'MOV #{signed(w&255,8)},R{n}'
 elif w>>12==7:s=f'ADD #{signed(w&255,8)},R{n}'
 elif w>>12 in [10,11]:s=f'{"BRA" if w>>12==10 else "BSR"} {p+4+signed(w&4095,12)*2:05x}'
 elif w&0xff00 in [0x8900,0x8b00,0x8d00,0x8f00]:s=f'{ {0x8900:"BT",0x8b00:"BF",0x8d00:"BT/S",0x8f00:"BF/S"}[w&0xff00]} {p+4+signed(w&255,8)*2:05x}'
 elif w==0xb:s='RTS'
 elif w==9:s='NOP'
 elif w&0xf0ff in [0x400b,0x402b]:s=f'{"JSR" if w&0xff==0xb else "JMP"} @R{n}'
 elif w>>12==6 and lo in [0,1,2,3,4,5,6,7]:s=f'MOV.{["B","W","L",""][lo%4]} '+(f'R{m}' if lo==3 else f'@R{m}'+('+' if lo>=4 else ''))+f',R{n}'
 elif w>>12==2 and lo in [0,1,2,4,5,6]:s=f'MOV.{["B","W","L"][lo%4]} R{m},'+('-' if lo>=4 else '')+f'@R{n}'
 elif w>>12==1:s=f'MOV.L R{m},@({lo*4},R{n})'
 elif w>>12==5:s=f'MOV.L @({lo*4},R{m}),R{n}'
 elif w>>12==3 and lo in [0,2,3,6,7,8,12]:s=f'{ {0:"CMP/EQ",2:"CMP/HS",3:"CMP/GE",6:"CMP/HI",7:"CMP/GT",8:"SUB",12:"ADD"}[lo]} R{m},R{n}'
 elif w>>12==2 and lo in [8,9,10,11]:s=f'{["TST","AND","XOR","OR"][lo-8]} R{m},R{n}'
 elif w&0xff00 in [0xc800,0xc900,0xca00,0xcb00]:s=f'{["TST","AND","XOR","OR"][(w>>8)-0xc8]} #{w&255},R0'
 elif w&0xf0ff in [0x4000,0x4001,0x4008,0x4009,0x4018,0x4019,0x4028,0x4029]:s=f'{ {0:"SHLL",1:"SHLR",8:"SHLL2",9:"SHLR2",0x18:"SHLL8",0x19:"SHLR8",0x28:"SHLL16",0x29:"SHLR16"}[w&255]} R{n}'
 print(f'{p:05x} {s}')
