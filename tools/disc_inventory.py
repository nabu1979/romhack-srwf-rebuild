"""Read-only raw MODE1/MODE2 ISO9660 inventory; optional private extraction."""
import argparse, hashlib, json
from pathlib import Path

def inventory(path, output=None):
    with Path(path).open('rb') as f:
        return _inventory(f, path, output)

def _inventory(f, path, output):
    sectors = Path(path).stat().st_size // 2352
    def read(lba, size):
        if lba < 0 or lba + (size + 2047)//2048 > sectors:
            raise ValueError('extent outside image')
        data = bytearray()
        while len(data) < size:
            f.seek(lba*2352); b = f.read(2352)
            if b[15] == 1: data.extend(b[16:2064])
            elif b[15] == 2 and b[16:20] == b[20:24] and not b[18]&32:
                data.extend(b[24:2072])
            else: raise ValueError('not a 2048-byte data sector')
            lba += 1
        return bytes(data[:size])
    def record(b):
        if len(b)<34: raise ValueError('short directory record')
        l, n = int.from_bytes(b[2:6],'little'), int.from_bytes(b[10:14],'little')
        if l!=int.from_bytes(b[6:10],'big') or n!=int.from_bytes(b[14:18],'big'):
            raise ValueError('endian mirror mismatch')
        return l,n,bool(b[25]&2),b[33:33+b[32]].decode('ascii').removesuffix(';1')
    pvd=read(16,2048)
    if pvd[:7] != b'\x01CD001\x01': raise ValueError('missing primary volume')
    rows=[]; seen=set()
    def walk(l,n,prefix=''):
        if (l,n) in seen: raise ValueError('directory cycle')
        seen.add((l,n)); data=read(l,n); pos=0
        while pos<len(data):
            size=data[pos]
            if not size: pos=(pos//2048+1)*2048; continue
            a,z,d,name=record(data[pos:pos+size]);pos+=size
            if name in ('\0','\1'): continue
            if '/' in name or name in ('.','..'): raise ValueError('unsafe filename')
            name=prefix+name; row={'path':name,'lba':a,'size':z,'directory':d}; rows.append(row)
            if d: walk(a,z,name+'/')
            elif output and z<=16*1024*1024:
                try: content=read(a,z)
                except ValueError as e: row['not_extracted']=str(e);continue
                dst=Path(output)/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(content)
                row['sha256']=hashlib.sha256(content).hexdigest()
    l,n,_,_=record(pvd[156:190]);walk(l,n)
    return {'volume':pvd[40:72].decode('ascii').strip(),'entries':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bin');p.add_argument('--extract');p.add_argument('--json',required=True);a=p.parse_args()
    Path(a.json).write_text(json.dumps(inventory(a.bin,a.extract),indent=2)+'\n')
