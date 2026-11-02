#!/usr/bin/env python3
"""Verify bounded MUSIC57 cold-boot and SoundSelect receipts from private states."""
import argparse, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_media_state import inspect_media
from inspect_f_skip_state import read_state
from inspect_duckstation_spu92 import inspect as inspect_spu
import inspect_main_ticks_stage13 as status


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('media','music-build','asset','states','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();core=(a.media/'FCORE.bound.BIN').read_bytes();media=json.loads((a.media/'build.json').read_text());mb=a.music_build.read_bytes();music=json.loads(mb);asset=json.loads((a.asset/'asset.json').read_text());archive=(a.asset/'archive68.bin').read_bytes()
 status.CORE=hashlib.sha256(core).hexdigest();status.BUILD=hashlib.sha256(mb).hexdigest()
 off=struct.unpack_from('<I',archive,4)[0]+4;sample=archive[off:off+asset['target']['active_adpcm_bytes']]
 if hashlib.sha256(archive).hexdigest()!=asset['target']['archive_sha256']:raise ValueError('asset identity')
 tags=['music57-boot-fan','music57-title-end','music57-no57-active','music57-no57-natural-end','music57-no57-stop','music57-no57-replay','music57-back56'];rows=[]
 for tag in tags:
  raw=(a.states/('stage22-'+tag+'.private.sav')).read_bytes();v=inspect_media(raw,core,media,music);s=status.inspect(raw,core,mb);spu=inspect_spu(raw);data,_=read_state(raw)
  if v['trial_fault'] or v['music']['fault'] or s['bank']['pending_mask'] or s['bank']['faults'] or s['bank']['producer_fault'] or s['native']['queue_count'] or s['native']['load_stage']:raise ValueError('unsettled or faulted state: '+tag)
  audible=[voice for voice in spu['voices'] if voice['phase'] and (voice['left'] or voice['right'])]
  has_sample=data.find(sample,data.index(b'\x03\0\0\0SPU')+7)>=0
  if tag in ('music57-boot-fan','music57-no57-active','music57-no57-replay'):
   if len(audible)!=1 or audible[0]['pitch']!=2048 or audible[0]['adsr1']!=255 or audible[0]['adsr2']!=8128 or not has_sample:raise ValueError('one-shot playback: '+tag)
   # State schema92 SPU RAM offset 5090 after marker, corroborated against
   # the pinned SPU serializer used by inspect_duckstation_spu92.
   ram0=data.index(b'\x03\0\0\0SPU')+7+5090;start=audible[0]['start_address_units8']*8
   if data[ram0+start:ram0+start+len(sample)]!=sample:raise ValueError('live SPU sample differs')
  if tag in ('music57-no57-natural-end','music57-no57-stop') and audible:raise ValueError('one-shot did not retire: '+tag)
  if tag=='music57-title-end' and (v['music']['record']!=49 or not v['music']['bound']):raise ValueError('title BGM return')
  if tag=='music57-back56' and (v['music']['record']!=61 or not v['music']['bound']):raise ValueError('custom BGM return')
  rows.append(dict(tag=tag,state_sha256=v['state_sha256'],code_ranges_match=v['live_code_ranges_match'],native_hooks_match=v['all_skip_hooks_match'],music=v['music'],bank=s['bank'],native=s['native'],audible_voices=audible,generated_sample_present=has_sample))
 result=dict(schema='music57-runtime-v1',conditions=dict(emulator='normal DuckStation, state schema92',ram_mib=8,cpu_percent=100,old_state_used=False,entry='cold boot -> title -> demo -> title -> options -> SoundSelect'),core_sha256=status.CORE,raw_sha256=media['image_sha256'],soundselect=dict(new_number=57,label='068',logical_cue=78,ps_archive=68),rows=rows,limits=['Finite snapshots, not continuous audio measurement or full-game acceptance.','Android/listening evaluation remains with the user.','Not a measurement of loading or runtime speed improvement.'])
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(verified=len(rows),tags=tags)))

if __name__=='__main__':main()
