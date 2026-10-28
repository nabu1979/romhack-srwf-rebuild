#!/usr/bin/env python3
"""Read-only structural inspection of a privately supplied Saturn SRWF BGM archive.
Never assigns a song title from archive ordinal. Writes metadata only.
"""
import argparse, hashlib, json, struct
from pathlib import Path

def sha(d): return hashlib.sha256(d).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('files',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 d=(a.files/'BGM.BIN').read_bytes(); hdr=struct.unpack_from('>I',d)[0]
 assert hdr%16==0 and hdr<len(d)
 records=[]
 for i in range(hdr//16):
  start,seq,dsp,end=struct.unpack_from('>4I',d,i*16)
  assert hdr<=start<seq<dsp<end<=len(d)
  if i: assert records[-1]['end']==start
  count=struct.unpack_from('>H',d,seq)[0]
  offsets=struct.unpack_from('>'+str(count)+'I',d,seq+2)
  assert offsets[0]==2+4*count
  songs=[]
  for j,off in enumerate(offsets):
   h=seq+off;ppqn,nt,normal,loop=struct.unpack_from('>4H',d,h)
   assert normal==8+nt*8 and loop<normal
   tempos=[dict(delta_ticks=dt,microseconds_per_quarter=mpqn) for dt,mpqn in struct.iter_unpack('>II',d[h+8:h+normal])]
   songs.append(dict(song_index_in_bank=j,header_offset=h,ppqn=ppqn,tempo_count=nt,events_offset=h+normal,loop_tempo_relative_offset=loop,tempos=tempos))
  records.append(dict(archive_record_index=i,table_offset=i*16,tone_offset=start,tone_size=seq-start,sequence_bank_offset=seq,sequence_bank_size=dsp-seq,dsp_offset=dsp,dsp_size=end-dsp,end=end,tone_sha256=sha(d[start:seq]),sequence_bank_sha256=sha(d[seq:dsp]),dsp_sha256=sha(d[dsp:end]),songs=songs,title=None))
 driver=(a.files/'SDDRVS.TSK').read_bytes();v=driver.find(b'Ver-');end=driver.find(b'\0',v)
 search=[]
 for f in sorted(a.files.iterdir()):
  if not f.is_file():continue
  data=f.read_bytes()
  for enc in ['shift_jis','euc_jp','utf-16-be','utf-16-le']:
   for s in ['ミオ','じょんがら','正調','サウンド']:
    needle=s.encode(enc);pos=data.find(needle)
    if pos>=0:search.append(dict(file=f.name,text=s,encoding=enc,offset=pos))
 out=dict(source='private supplied SS F media',bgm_size=len(d),bgm_sha256=sha(d),table_size=hdr,record_count=len(records),driver_sha256=sha(driver),driver_version_text_offset=v,driver_version_text=driver[v:end].decode('ascii'),text_search_matches=search,title_mapping_status='UNRESOLVED: label32 must not be equated with archive record31 or32',records=records)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='records'},ensure_ascii=False))
if __name__=='__main__':main()
