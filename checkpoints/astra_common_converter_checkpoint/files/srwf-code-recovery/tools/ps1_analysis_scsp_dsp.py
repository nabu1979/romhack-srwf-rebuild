#!/usr/bin/env python3
"""Read-only SCSP DSP topology inventory; does not execute microinstructions.
Register geometry: Sega SCSP manual p04_14/p05_10.
Bitfield interpretation cross-checked with MAME scspdsp.cpp (reference model,
not independently measured hardware). Runtime coefficient changes unknown.
"""
import argparse,struct,json,hashlib
from pathlib import Path
def fields(w):
 a,b,c,d=w
 return dict(tra=a>>8&127,twt=a>>7&1,twa=a&127,xsel=b>>15,ysel=b>>13&3,ira=b>>6&63,iwt=b>>5&1,iwa=b&31,table=c>>15,mwt=c>>14&1,mrd=c>>13&1,ewt=c>>12&1,ewa=c>>8&15,adrl=c>>7&1,frcl=c>>6&1,shift=c>>4&3,yrl=c>>3&1,negb=c>>2&1,zero=c>>1&1,bsel=c&1,nofl=d>>15,coef=d>>9&63,masa=d>>2&31,adreb=d>>1&1,nxadr=d&1)
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('record',type=int);p.add_argument('output',type=Path);a=p.parse_args()
 if 'private'not in a.output.resolve().parts:raise ValueError('private output required')
 b=a.archive.read_bytes();_,_,start,end=struct.unpack_from('>4I',b,16*a.record);d=b[start:end]
 if len(d)!=0x540:raise ValueError('not verified EXB geometry')
 coef=struct.unpack_from('>64h',d,0x40);madr=struct.unpack_from('>32H',d,0xc0);steps=[]
 for i in range(128):
  w=struct.unpack_from('>4H',d,0x140+i*8)
  if any(w):steps.append(dict(step=i,**fields(w)))
 result=dict(status='STATIC_TOPOLOGY_NOT_DSP_AUDIO',sha256=hashlib.sha256(d).hexdigest(),name=d[:32].split(b'\0')[0].decode('ascii'),geometry='header0x40 then mapped SCSP0x700..0xbff including reservedgap',coef=list(coef),madrs=list(madr),steps=steps,mix_inputs=sorted(set(s['ira']-32 for s in steps if s['xsel']and 32<=s['ira']<48)),effect_returns=sorted(set(s['ewa']for s in steps if s['ewt'])),address_modulated_memory_steps=[s['step']for s in steps if(s['mrd']or s['mwt'])and s['adreb']],limits=['EXB loader binding/ring-base and runtime COEF updates unverified','Static decode only, not a DSP emulator or audio-rendered transfer function'])
 a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ['name','mix_inputs','effect_returns','address_modulated_memory_steps']}))
if __name__=='__main__':main()
