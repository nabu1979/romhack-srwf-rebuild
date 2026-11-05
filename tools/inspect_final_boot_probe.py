#!/usr/bin/env python3
"""Authenticate loaded Final boot probe code and SetMem8 publication."""
import argparse,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_duckstation_spu92 import inspect as inspect_spu

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('state','boot','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();m=json.loads((a.boot/'build.json').read_text());core=(a.boot/'FCORE.BIN').read_bytes();raw=a.state.read_bytes();_,ram=read_state(raw)
 if hashlib.sha256(core).hexdigest()!=m['core_sha256']:raise ValueError('core identity')
 for lo,hi in m['contract']['code_ranges']:
  if ram[lo-0x80000000:hi-0x80000000]!=core[lo-0x80200000:hi-0x80200000]:raise ValueError('loaded code mismatch')
 for address,_,after in m['contract']['patches']:
  if struct.unpack_from('<I',ram,address-0x80000000)[0]!=after:raise ValueError('loader did not publish hook')
 for name,size in [('final_map_script',44627),('final_map_meta',782)]:
  if name in m['symbols']:
   address=m['symbols'][name]
   if ram[address-0x80000000:address-0x80000000+size]!=core[address-0x80200000:address-0x80200000+size]:raise ValueError('live Final display asset '+name)
 block=m['contract'].get('index_block')
 if block:
  actual=ram[block['destination']-0x80000000:block['destination']-0x80000000+block['size']]
  if hashlib.sha256(actual).hexdigest()!=block['after_sha256']:raise ValueError('live Final BGM index')
 def values(name,count=1,signed=False):
  return list(struct.unpack_from('<'+('i' if signed else 'I')*count,ram,m['symbols'][name]-0x80000000))
 music=dict(zip('ticks source_steps at_sample source_fraction event_budget record quality initialized bound busy fault'.split(),struct.unpack_from('<7I4B',ram,m['symbols']['status']-0x80000000)))
 spu=inspect_spu(raw)
 voices=[v for v in spu["voices"] if v["phase"] and (v["left"] or v["right"])]
 diagnostics=dict(music=music,spu_active_voices=len(voices),routes_ready=values('routes_ready')[0],trial_fault=values('trial_fault')[0],active_owner=values('active_owner',signed=True)[0],active_vab=values('active_vab',signed=True)[0],main=values('rmp_diagnostics',7),ticks=values('srwf_main_ticks',3))
 if 'final_main_yield' in m['symbols']:
  diagnostics['clock']=dict(card_gate=values('final_card_gate',2),song_ticks=values('final_song_ticks',4),main_yield=values('final_main_yield',5))
 if 'f_prologue' in m['symbols']:diagnostics['prologue']=dict(zip(('callback_visits','extra_updates'),values('f_prologue',2)))
 if 'final_io' in m['symbols']:
  diagnostics['blocking_io']=dict(zip('movie save directory pause resume error discarded active lease generation'.split(),values('final_io',10)))
 a.out.write_text(json.dumps(dict(emulator_serial=raw[136:168].split(b'\0',1)[0].decode('ascii'),state_sha256=hashlib.sha256(raw).hexdigest(),core_sha256=m['core_sha256'],all_code_matches=True,diagnostics=diagnostics,setmem8_published=True,audio_adapter_hooks_enabled=m.get("audio_adapter_hooks_enabled",False),custom_bgm_assets_enabled=m.get("custom_bgm_assets_enabled",False),limits=['Boot loader success does not establish custom playback or battle skip.']),indent=2)+'\n')
if __name__=='__main__':main()
