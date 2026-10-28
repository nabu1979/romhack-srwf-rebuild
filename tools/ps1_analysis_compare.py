"""Rank cross-platform melodic fragments, not song-name identification.

Eight-note pitch-class fragments discard rhythm/timbre and can collide.
Scores are supporting evidence only; never a positive title proof.
"""
import argparse,collections,json,struct
from pathlib import Path
from ps1_analysis_seq import parse

def grams(notes):
    channels=collections.defaultdict(list)
    for ch,key in notes:channels[ch].append(key)
    return {tuple((k-ns[i])%12 for k in ns[i:i+8])
            for ns in channels.values() for i in range(len(ns)-7)
            if len(set(ns[i:i+8]))>=4}

def compare(archive,ss_metadata):
    b=Path(archive).read_bytes();ss=json.loads(Path(ss_metadata).read_text())['records']
    sg=[grams([(n['channel'],n['key']) for n in r['notes']]) for r in ss]
    count=struct.unpack_from('<I',b)[0]//4-1;results=[]
    for index in range(count):
        s=struct.unpack_from('<I',b,index*4)[0]+index*4
        e=struct.unpack_from('<I',b,(index+1)*4)[0]+(index+1)*4
        if e-s<16:continue
        vh=s+struct.unpack_from('<I',b,s)[0];r=parse(b[s+8:vh])
        notes=[(v['status']&15,v['data'][0]) for v in r['events'] if v.get('status',0)>>4==9 and v['data'][1]]
        g=grams(notes);scores=sorted([(len(g&x),i) for i,x in enumerate(sg)],reverse=True)
        results.append({'ps_final_archive_index':index,'fragments':len(g),'ss_candidates':[{'index':i,'matched_fragments':n} for n,i in scores[:5]]})
    return {'warning':'Fragment similarity is not title identification or playback validation.','results':results}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('ss_metadata');p.add_argument('--out',required=True);a=p.parse_args()
    Path(a.out).write_text(json.dumps(compare(a.archive,a.ss_metadata),indent=2)+'\n')
