"""Small self-authored static 68000 instruction formatter, NOT an emulator.
Unknown words remain .word. Linear ranges can include data; branch boundaries
and effective addresses must be corroborated before semantic claims.
"""
import struct,argparse
from pathlib import Path
class Decoder:
 def __init__(self,data):self.d=data
 def word(self):v=struct.unpack_from('>H',self.d,self.p)[0];self.p+=2;return v
 def signed(self,v,bits):return v-(1<<bits) if v&(1<<(bits-1)) else v
 def ea(self,code,size):
  mode=code>>3;r=code&7
  if mode==0:return f'D{r}'
  if mode==1:return f'A{r}'
  if mode==2:return f'(A{r})'
  if mode==3:return f'(A{r})+'
  if mode==4:return f'-(A{r})'
  if mode==5:return f'{self.signed(self.word(),16):+#x}(A{r})'
  if mode==6:
   ext=self.word();return f'{self.signed(ext&255,8):+#x}(A{r},{"A" if ext&0x8000 else "D"}{ext>>12&7}.{"l" if ext&0x800 else "w"})'
  if r==0:return f'${self.word():04x}.w'
  if r==1:return f'${self.word()<<16|self.word():08x}.l'
  if r==2:
   p=self.p;return f'${p+self.signed(self.word(),16):04x}(PC)'
  if r==3:
   ext=self.word();return f'PCINDEX(${ext:04x})'
  if r==4:return '#$'+(f'{self.word()<<16|self.word():08x}' if size==4 else f'{self.word():04x}')
  raise ValueError('reservedEA')
 def one(self,p):
  self.p=p;w=self.word();size={1:1,2:4,3:2}.get(w>>12);szname={1:'b',2:'w',4:'l'}
  if size:
   src=self.ea(w&63,size);dst=self.ea(((w>>6)&7)*8+((w>>9)&7),size);s=f'MOVE.{szname[size]} {src},{dst}'
  elif w&0xfb80==0x4880 and w&0x38:
   mask=self.word();ea=self.ea(w&63,4 if w&0x40 else 2);s=f'MOVEM {mask:#06x},{ea}' if not w&0x400 else f'MOVEM {ea},{mask:#06x}'
  elif w in [0x46fc,0x44fc]:s=f'MOVE #${self.word():04x},'+('SR' if w==0x46fc else 'CCR')
  elif w==0x40e7:s='MOVE SR,-(A7)'
  elif w==0x46df:s='MOVE (A7)+,SR'
  elif w==0x4e75:s='RTS'
  elif w==0x4e73:s='RTE'
  elif w==0x4e71:s='NOP'
  elif w&0xf100==0x7000:s=f'MOVEQ #{self.signed(w&255,8)},D{w>>9&7}'
  elif w>>12==6:
   off=self.signed(w&255,8);off=self.signed(self.word(),16) if off==0 else off;s=f'{["BRA","BSR","BHI","BLS","BCC","BCS","BNE","BEQ","BVC","BVS","BPL","BMI","BGE","BLT","BGT","BLE"][w>>8&15]} ${p+2+off:04x}'
  elif w&0xf1c0==0x41c0:s=f'LEA {self.ea(w&63,4)},A{w>>9&7}'
  elif w&0xffc0 in (0x4e80,0x4ec0):s=f'{"JSR" if w&0xffc0==0x4e80 else "JMP"} {self.ea(w&63,4)}'
  elif w&0xf0f8==0x50c8:s=f'DBcc{w>>8&15} D{w&7},${p+2+self.signed(self.word(),16):04x}'
  elif w&0xff00 in [0,0x200,0x400,0x600,0xa00,0xc00] and (w>>6&3)!=3:
   size=(1,2,4)[w>>6&3];imm=self.ea(60,size);s=f'{ {0:"ORI",0x200:"ANDI",0x400:"SUBI",0x600:"ADDI",0xa00:"EORI",0xc00:"CMPI"}[w&0xff00]}.{szname[size]} {imm},{self.ea(w&63,size)}'
  elif w&0xff00 in [0x4200,0x4400,0x4600,0x4a00] and (w>>6&3)!=3:
   size=(1,2,4)[w>>6&3];s=f'{ {0x4200:"CLR",0x4400:"NEG",0x4600:"NOT",0x4a00:"TST"}[w&0xff00]}.{szname[size]} {self.ea(w&63,size)}'
  elif w&0xf000==0x5000 and (w>>6&3)!=3:
   size=(1,2,4)[w>>6&3];s=f'{"SUBQ" if w&0x100 else "ADDQ"}.{szname[size]} #{w>>9&7 or 8},{self.ea(w&63,size)}'
  elif w&0xff00==0x800:
   bit=self.word();s=f'{["BTST","BCHG","BCLR","BSET"][w>>6&3]} #{bit},{self.ea(w&63,1)}'
  elif w&0xf1c0 in [0xc0c0,0xc1c0,0x80c0,0x81c0]:
   typ={0xc0c0:'MULU',0xc1c0:'MULS',0x80c0:'DIVU',0x81c0:'DIVS'}[w&0xf1c0];s=f'{typ} {self.ea(w&63,2)},D{w>>9&7}'
  elif w>>12 in [8,9,11,12,13]:
   op=w>>6&7;reg=w>>9&7;base={8:'OR',9:'SUB',11:'CMP',12:'AND',13:'ADD'}[w>>12]
   if op in [3,7]:
    size=2 if op==3 else 4;s=f'{base}A.{szname[size]} {self.ea(w&63,size)},A{reg}'
   else:
    size=(1,2,4)[op&3];ea=self.ea(w&63,size);s=f'{base}.{szname[size]} '+(f'D{reg},{ea}' if op&4 else f'{ea},D{reg}')
  elif w>>12==14 and w>>6&3!=3:
   size=(1,2,4)[w>>6&3];typ=['AS','LS','ROX','RO'][w>>3&3]+('L' if w&0x100 else 'R');cnt=f'D{w>>9&7}' if w&0x20 else f'#{w>>9&7 or 8}';s=f'{typ}.{szname[size]} {cnt},D{w&7}'
  elif w&0xfff8==0x4840:s=f'SWAP D{w&7}'
  elif w&0xfff8 in [0x4880,0x48c0]:s=f'EXT.{"w" if w&0xfff8==0x4880 else "l"} D{w&7}'
  else:s=f'.word ${w:04x}'
  return self.p,s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('file',type=Path);a.add_argument('start',type=lambda s:int(s,0));a.add_argument('end',type=lambda s:int(s,0));args=a.parse_args();d=Decoder(args.file.read_bytes());p=args.start
 while p<args.end:
  try:q,s=d.one(p)
  except (ValueError,IndexError):q,s=p+2,'.word unsupported'
  print(f'{p:04x}: {s}');p=q
