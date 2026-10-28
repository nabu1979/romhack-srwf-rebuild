"""Read-only F/F-final SEQ/VAB archive structural audit. No assets emitted."""
import argparse, hashlib, json, struct
from pathlib import Path

def audit(path, paired):
    b=Path(path).read_bytes()
    u32=lambda off:struct.unpack_from('<I',b,off)[0]
    table=u32(0)
    if table%4 or table>len(b): raise ValueError('bad table')
    bounds=[u32(i)+i for i in range(0,table,4)]
    ranges=list(zip(bounds[::2],bounds[1::2])) if paired else list(zip(bounds,bounds[1:]))
    rows=[]
    for i,(s,e) in enumerate(ranges):
        if not table<=s<=e<=len(b): raise ValueError('bad extent')
        row={'index':i,'start':s,'end':e,'size':e-s}
        if e-s<16: row['empty']=True;rows.append(row);continue
        vh=s+u32(s);vb=s+4+u32(s+4)
        if not s+8<=vh<=vb<=e: raise ValueError('bad inner bounds')
        if b[s+8:s+12]!=b'pQES' or b[vh:vh+4]!=b'pBAV':raise ValueError('bad signature')
        magic,version,bank_id,total,reserved,programs,tones,samples,volume,pan,_,_,_=struct.unpack_from('<4sIIIHHHHBBBBI',b,vh)
        expected=32+128*16+programs*16*32+256*2
        if vb-vh!=expected or total!=e-vh:raise ValueError('VAB geometry mismatch')
        sizes=struct.unpack_from('<256H',b,vb-512)
        sample_bytes=sum(sizes)*8
        if sample_bytes!=e-vb:raise ValueError('sample lengths mismatch')
        row.update(seq_size=vh-s-8,vh_size=vb-vh,sample_bytes=sample_bytes,programs=programs,tones=tones,samples=samples,vab_volume=volume,vab_pan=pan,ppqn=int.from_bytes(b[s+16:s+18],'big'),tempo_us=int.from_bytes(b[s+18:s+21],'big'),sha256=hashlib.sha256(b[s:e]).hexdigest())
        rows.append(row)
    return {'file_sha256':hashlib.sha256(b).hexdigest(),'table_bytes':table,'paired':paired,'entries':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('file');p.add_argument('--paired',action='store_true');p.add_argument('--out',required=True);a=p.parse_args()
    Path(a.out).write_text(json.dumps(audit(a.file,a.paired),indent=2)+'\n')
