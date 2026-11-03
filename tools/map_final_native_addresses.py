#!/usr/bin/env python3
"""Derive address candidates from paired MIPS instruction neighborhoods.
No source rewriting: ambiguous or missing data-flow matches remain unresolved.
"""
import argparse, collections, hashlib, json, struct
from pathlib import Path
from locate_final_hook_candidates import normalize
BASE=0x80010000

def signed(x):return x-65536 if x&32768 else x

def references(data,gp):
    w=struct.unpack('<'+'I'*(len(data)//4),data[:len(data)//4*4]);out=[]
    for i,x in enumerate(w):
        op=x>>26;rs=x>>21&31;rt=x>>16&31
        if rs==28 and (op in (9,13) or 32<=op<=43):
            out.append((i*4,((gp|(x&65535)) if op==13 else (gp+signed(x&65535))&0xffffffff),'gp',None))
        if op!=15:continue
        hi=(x&65535)<<16
        for j in range(i+1,min(i+13,len(w))):
            y=w[j];o=y>>26;s=y>>21&31;t=y>>16&31
            if s==rt and (o in (9,13) or 32<=o<=43):
                addr=(hi|(y&65535)) if o==13 else (hi+signed(y&65535))&0xffffffff
                out.append((j*4,addr,'lui',i*4))
            # Conservative basic-block and register lifetime boundary.
            if o in (1,2,3,4,5,6,7) or (o==0 and y&63 in (8,9)):break
            if (o in (8,9,10,11,12,13,14,15) or 32<=o<=39) and t==rt:break
            if o==0 and (y>>11&31)==rt:
                # Indexed array base: ADDU combines the known high half with
                # a dynamic index; retain the constant displacement evidence.
                if y&63==33 and (s==rt or t==rt):continue
                break
    return out

def map_addresses(f,final,wanted):
    a=f[0x800:];b=final[0x800:];na,nb=normalize(a),normalize(b)
    refs=references(a,0x80145184);other=collections.defaultdict(list)
    for off,addr,kind,hi in references(b,0x80147684):other[(off,kind)].append((addr,hi))
    evidence=collections.defaultdict(list)
    for off,addr,kind,hi in refs:
        if addr not in wanted:continue
        lo=max(0,min(off-32,hi if hi is not None else off));end=min(len(a),off+64)
        pat=na[lo:end];hits=[];p=0
        while (p:=nb.find(pat,p))>=0:
            if p%4==0:hits.append(p)
            p+=1
        if len(hits)!=1:continue
        dst=hits[0]+off-lo
        for value,h in other[(dst,kind)]:
            if hi is not None and h!=hits[0]+hi-lo:continue
            evidence[addr].append(dict(f_instruction=hex(BASE+off),final_instruction=hex(BASE+dst),target=hex(value),mode=kind))
    rows=[]
    for addr in sorted(wanted):
        values=sorted({e['target'] for e in evidence[addr]})
        rows.append(dict(f_address=hex(addr),candidates=values,evidence=evidence[addr],resolved=len(values)==1))
    return dict(f_sha256=hashlib.sha256(f).hexdigest(),final_sha256=hashlib.sha256(final).hexdigest(),rows=rows,
                limits=['Conservative local data flow, no runtime validation.','All distinct evidence must agree; no constant delta fallback.'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('f','final','references','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();wanted={int(k,16) for k in json.loads(a.references.read_text()) if int(k,16)>=0x80120000}
    a.out.write_text(json.dumps(map_addresses(a.f.read_bytes(),a.final.read_bytes(),wanted),indent=2)+'\n')
