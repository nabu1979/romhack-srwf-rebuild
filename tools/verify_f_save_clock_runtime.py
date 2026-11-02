#!/usr/bin/env python3
"""Check cold-boot save, resumed score rate, and memory-card reload receipts."""
import argparse,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_media_state import inspect_media
from inspect_f_skip_state import read_state
import inspect_main_ticks_stage13 as status

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('media','music-build','states','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();m=json.loads((a.media/'build.json').read_text());core=(a.media/'FCORE.bound.BIN').read_bytes();mb=a.music_build.read_bytes();music=json.loads(mb);sy=m['save_clock']['symbols']
 status.CORE=hashlib.sha256(core).hexdigest();status.BUILD=hashlib.sha256(mb).hexdigest();rows=[]
 for tag in ['saveclock-cold-saved','saveclock-cold-later','saveclock-reloaded-settled']:
  raw=(a.states/('stage22-'+tag+'.private.sav')).read_bytes();v=inspect_media(raw,core,m,music);s=status.inspect(raw,core,mb);_,ram=read_state(raw)
  if v['trial_fault'] or v['music']['fault'] or s['bank']['pending_mask'] or s['bank']['faults'] or s['native']['queue_count'] or s['native']['load_stage']:raise ValueError('unsettled or faulted '+tag)
  if not v['music']['bound'] or s['main_ticks']['pending']>4:raise ValueError('not resumed '+tag)
  n=struct.unpack_from('<I',ram,sy['calls']-0x80000000)[0]
  receipt=struct.unpack_from('<4Ii',ram,sy['rows']-0x80000000+((n-1)&7)*20) if n else None
  if tag!='saveclock-reloaded-settled' and (n!=1 or receipt[4]!=0x6006 or receipt[1]!=receipt[3] or receipt[2]-receipt[3]<100):raise ValueError('save handler receipt '+tag)
  if tag=='saveclock-reloaded-settled' and n!=0:raise ValueError('reload must start from a fresh boot')
  rows.append(dict(tag=tag,state_sha256=v['state_sha256'],code_ranges_match=v['live_code_ranges_match'],all_native_hooks_match=True,music=v['music'],main_ticks=s['main_ticks'],save_calls=n,save_receipt=receipt,trial_fault=v['trial_fault'],bank=s['bank']))
 first,last=rows[:2];dt=last['music']['ticks']-first['music']['ticks'];ds=last['music']['source_steps']-first['music']['source_steps']
 if dt<=0 or abs(ds-dt*44100/5280)>40:raise ValueError('score catch-up or stopped score')
 result=dict(schema='srwf-save-clock-runtime-v1',conditions=dict(emulator='normal DuckStation',ram_mib=8,cpu_percent=100,entry='cold boot; no injected state'),core_sha256=status.CORE,raw_sha256=m['image_sha256'],rows=rows,rate=dict(ticks=dt,source_steps=ds,expected_source_steps=dt*44100/5280),limits=['Music pauses during synchronous memory-card operations.','One finite map save and subsequent reload; not all game save paths or Android acceptance.'])
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['rate']))
if __name__=='__main__':main()
