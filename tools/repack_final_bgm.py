#!/usr/bin/env python3
"""Repack hash-pinned Final boundary archive with explicit staged VAB banks.
Private component only: requires a Final-specific resident driver and loader.
No media or executable writes.
"""
import argparse, hashlib, json, struct
from pathlib import Path
from ps1_analysis_archive import audit
from ps1_analysis_compare import extents
ORIGINAL='e052a1a0b93233246f36c387af52ea8d7820942123337ec1f4fcceeb6126361f'

def record(index, vh, vb):
    if type(index) is not int or not 0<=index<65: raise ValueError('SS record')
    if len(vh)<2592 or vh[:4]!=b'pBAV': raise ValueError('VAB signature')
    programs=struct.unpack_from('<H',vh,18)[0]
    if len(vh)!=2592+512*programs: raise ValueError('VH geometry')
    if struct.unpack_from('<I',vh,12)[0]!=len(vh)+len(vb):raise ValueError('VAB total')
    if sum(struct.unpack_from('<256H',vh,len(vh)-512))*8!=len(vb):raise ValueError('VB sizes')
    seq=b'pQES'+struct.pack('>IH',1,96)+(500000).to_bytes(3,'big')+bytes([4,2,0,255,47,0,0])+b'SFTR'+bytes([2,index,0,0xa7^index])
    return struct.pack('<II',8+len(seq),4+len(seq)+len(vh))+seq+vh+vb

def repack(original, replacements):
    if hashlib.sha256(original).hexdigest()!=ORIGINAL:raise ValueError('Final archive identity')
    table,ranges=extents(original,'boundaries')
    if table!=320 or len(ranges)!=79:raise ValueError('Final geometry')
    if any(type(k)is not int or k<0 or k>=79 or ranges[k][1]-ranges[k][0]<16 for k in replacements):
        raise ValueError('invalid or empty entry replacement')
    out=bytearray(table);rows=[]
    for i,(lo,hi) in enumerate(ranges):
        start=len(out);struct.pack_into('<I',out,i*4,start-i*4)
        payload=replacements.get(i,original[lo:hi])
        if len(payload)%4:raise ValueError('word alignment')
        out.extend(payload);rows.append(dict(index=i,replaced=i in replacements,start=start,end=len(out),sha256=hashlib.sha256(payload).hexdigest()))
    struct.pack_into('<I',out,79*4,len(out)-79*4)
    _,check=extents(out,'boundaries')
    for r,(lo,hi),(oldlo,oldhi) in zip(rows,check,ranges):
        if (lo,hi)!=(r['start'],r['end']):raise ValueError('boundary roundtrip')
        if not r['replaced'] and out[lo:hi]!=original[oldlo:oldhi]:raise ValueError('native entry changed')
    return bytes(out),rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('original','banks','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output required')
    specs=json.loads(a.banks.read_text());replacements={}
    for r in specs:
        if r['ps_archive'] in replacements:raise ValueError('duplicate route')
        vh,vb=Path(r['vh']).read_bytes(),Path(r['vb']).read_bytes()
        if hashlib.sha256(vh).hexdigest()!=r['vh_sha256'] or hashlib.sha256(vb).hexdigest()!=r['vb_sha256']:raise ValueError('bank identity')
        replacements[r['ps_archive']]=record(r['ss_record'],vh,vb)
    out,rows=repack(a.original.read_bytes(),replacements);a.out.write_bytes(out)
    result=audit(a.out,False)
    a.out.with_suffix('.report.json').write_text(json.dumps(dict(sha256=result['file_sha256'],replaced=len(replacements),rows=rows,media_emitted=False,runtime_validated=False),indent=2)+'\n')
