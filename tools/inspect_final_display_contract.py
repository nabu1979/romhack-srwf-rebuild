#!/usr/bin/env python3
"""Find Final MAP display counterparts; report unresolved ownership/layout.
Only hashes, addresses and evidence are emitted, never game assets or patches.
"""
import argparse,hashlib,json,re,struct
from pathlib import Path
from map_final_native_addresses import map_addresses
from locate_final_hook_candidates import normalize
from inspect_final_skip_contract import F_SHA,FINAL_SHA

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('f','final','f-map','final-map','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();f=a.f.read_bytes();g=a.final.read_bytes()
    if hashlib.sha256(f).hexdigest()!=F_SHA or hashlib.sha256(g).hexdigest()!=FINAL_SHA:raise ValueError('original EXE identity')
    fm=a.f_map.read_bytes();gm=a.final_map.read_bytes()
    if hashlib.sha256(fm).hexdigest()!='7d3d06526bb6d72e379249f1818ff722dfb03f245b6888eb6cfd32d7a1355a80' or hashlib.sha256(gm).hexdigest()!='790006603397ca0e963fcab5bbae4caca6573707c9389aef883b7bbc3fcc7534':raise ValueError('MAP script identity')
    scripts=[]
    for name,lo,hi in [('hp_bar',0x12ba,0x1370),('damage',0x1521,0x15c3)]:
        data=fm[lo:hi];hits=[];pos=0
        while (pos:=gm.find(data,pos))>=0:hits.append(pos);pos+=1
        if len(hits)!=1:raise ValueError('unique MAP subscript '+name)
        scripts.append(dict(name=name,f_offset=hex(lo),final_offset=hex(hits[0]),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),byte_identical=True))
    source=(Path(__file__).resolve().parents[1]/'driver/skip/f_skip_display.c').read_text()
    addresses={int(x,16) for x in re.findall(r'0x80[0-9a-fA-F]{6}',source)}
    globals_=map_addresses(f,g,{x for x in addresses if 0x80140000<=x<0x80200000})['rows']
    for row in globals_:
        row['evidence_count']=len(row['evidence']);row['evidence']=row['evidence'][:4]
    functions=[];nf=normalize(f[2048:]);ng=normalize(g[2048:])
    for address in sorted(x for x in addresses if 0x80050000<=x<0x80140000):
        off=address-0x80010000;pattern=nf[off:off+96];hits=[];pos=0
        while (pos:=ng.find(pattern,pos))>=0:
            if pos%4==0:hits.append(hex(pos+0x80010000))
            pos+=1
        functions.append(dict(f_address=hex(address),candidates=hits,reviewed=False))
    def word(address):return struct.unpack_from('<I',g,address-0x80010000+2048)[0]
    # Final enqueue takes its base from HEADER and indexes 32 queue records.
    checks={0x8006096c:0x3c028015,0x80060970:0x244914c8,0x8006099c:0xa0640208,0x800609b8:0x91220408,0x800609c8:0xa1220408}
    for address,expected in checks.items():
        if word(address)!=expected:raise ValueError('Final queue member contract')
    derived=dict(header='0x801514c8',queue='0x801516d0',queue_count='0x801518d0',evidence={hex(k):hex(v) for k,v in checks.items()})
    result=dict(derived_queue=derived,f_sha256=F_SHA,final_sha256=FINAL_SHA,map_scripts=scripts,globals=globals_,functions=functions,patch_emitted=False,limits=['Matching subscript bytes do not establish surrounding MAP ownership or metadata layout.','Native function candidates require operand and runtime review.','Do not copy F GPU caches, packet pools or member offsets without Final captures.'])
    a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
