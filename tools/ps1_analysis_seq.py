"""Read-only PS1 SEQ event extraction for cross-version identity research."""
import argparse,json,struct
from pathlib import Path

def parse(q):
    if q[:8]!=b'pQES\x00\x00\x00\x01':raise ValueError('SEQ version')
    pos=15; tick=0;running=None;events=[]
    def vlq():
        nonlocal pos
        n=0
        for _ in range(4):
            c=q[pos];pos+=1;n=(n<<7)|(c&127)
            if c<128:return n
        raise ValueError('VLQ exceeds four bytes')
    while pos<len(q):
        start=pos;tick+=vlq();status=q[pos]
        if status&128:pos+=1
        elif running is None: raise ValueError('missing running status')
        else:status=running
        if status<240:
            running=status;n=1 if status>>4 in (12,13) else 2
            data=list(q[pos:pos+n]);pos+=n
            if len(data)!=n or any(c&128 for c in data):raise ValueError('bad MIDI data')
            events.append({'tick':tick,'status':status,'data':data})
        elif status==255:
            kind=q[pos];pos+=1
            # PS1 SEQ omits SMF's meta-length byte for supported events.
            if kind==47:events.append({'tick':tick,'end':True});break
            if kind==81:n=3
            else:raise ValueError(f'unknown meta {kind:x} at {start:x}')
            events.append({'tick':tick,'meta':kind,'data':list(q[pos:pos+n])});pos+=n
        else:raise ValueError(f'unsupported status {status:x} at {start:x}')
    return {'ppqn':int.from_bytes(q[8:10],'big'),'initial_tempo_us':int.from_bytes(q[10:13],'big'),'events':events}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('index',type=int);p.add_argument('--paired',action='store_true');p.add_argument('--out',required=True);a=p.parse_args()
    b=Path(a.archive).read_bytes();off=a.index*(8 if a.paired else 4);s=struct.unpack_from('<I',b,off)[0]+off;vh=s+struct.unpack_from('<I',b,s)[0]
    Path(a.out).write_text(json.dumps(parse(b[s+8:vh]),indent=2)+'\n')
