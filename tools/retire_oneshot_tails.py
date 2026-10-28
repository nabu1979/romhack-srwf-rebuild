"""Repair legacy converted one-shot silent loops without changing decoded PCM.
Input is a private converter package. Every original sample hash is checked;
forward loops, sizes, offsets and ADPCM payload nibbles remain unchanged.
"""
import argparse,hashlib,json
from pathlib import Path
from spu_adpcm import decode_playback

def repair(vb,samples):
 out=bytearray(vb);changes=[];end=0
 for s in samples:
  offset=s['bank_offset'];size=s['adpcm_size']
  if offset!=end or not size or size%16:raise ValueError('sample geometry')
  old=vb[offset:offset+size];end+=size
  if hashlib.sha256(old).hexdigest()!=s['sha256']:raise ValueError('sample hash')
  if s['source_geometry'][-1]!='off':continue
  if old[-16:]!=bytes([0,7])+bytes(14) or any(old[i+1]&1 for i in range(0,size-16,16)):raise ValueError('legacy one-shot terminal contract')
  new=old[:-15]+bytes([1])+old[-14:]
  frames=(size//16+2)*28
  if decode_playback(old,frames)!=decode_playback(new,frames):raise ValueError('PCM differs')
  at=offset+size-15;out[at]=1;changes.append(dict(sample_id=s['sample_id'],offset=at,old=7,new=1,decoded_pcm_equal=True,sample_sha256=hashlib.sha256(new).hexdigest()))
 if end!=len(vb):raise ValueError('unmapped bank bytes')
 if [i for i,(x,y)in enumerate(zip(vb,out))if x!=y]!=[x['offset']for x in changes]:raise ValueError('unexpected changes')
 return bytes(out),changes

def main():
 p=argparse.ArgumentParser();p.add_argument('--vb',type=Path,required=True);p.add_argument('--metadata',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 old=a.vb.read_bytes();new,changes=repair(old,json.loads(a.metadata.read_text())['samples'])
 with a.out.open('xb')as f:f.write(new)
 report=dict(input_sha256=hashlib.sha256(old).hexdigest(),output_sha256=hashlib.sha256(new).hexdigest(),bytes=len(new),changes=changes,scope='one-shot end flags only; forward loops and every decoded PCM sample unchanged; hardware occupancy requires game test')
 a.out.with_suffix(a.out.suffix+'.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
