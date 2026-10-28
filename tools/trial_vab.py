#!/usr/bin/env python3
"""Build private VAB staging bank; custom adapter must override per-note registers.
One tone per original key region, channel-specific programs. This is NOT a
normal SEQ replacement: neutral gain/pitch and representative ADSR are placeholders
for source-aware note setup BEFORE the original engine's pending KON is flushed.
"""
import json,struct,argparse,hashlib
from pathlib import Path
from pack_trial_score import load_package

def build(events,ins,adpcm,envelopes,priority):
 if not 0<=priority<=127:raise ValueError('priority')
 pairs=sorted({(n['program'],n['channel']) for n in events['notes']})
 if len(pairs)>128:raise ValueError('program capacity')
 samples=ins['samples'];sizes=[0];end=0
 for s in samples:
  if s['bank_offset']!=end or s['adpcm_size']%16 or not s['adpcm_size'] or s['adpcm_size']//8>65535:raise ValueError('sample geometry')
  data=adpcm[end:end+s['adpcm_size']]
  if hashlib.sha256(data).hexdigest()!=s['sha256']:raise ValueError('sample hash')
  sizes.append(s['adpcm_size']//8);end+=s['adpcm_size']
 if end!=len(adpcm) or len(sizes)>256:raise ValueError('sample count/length')
 params={}
 for r in envelopes['records']:params.setdefault(r['sample_id'],r['adsr'])
 programs=bytearray(128*16);tones=bytearray(len(pairs)*512);mapping=[];nt=0
 for new,(old,ch) in enumerate(pairs):
  regions=[r for r in ins['instruments'][old]['regions'] if r['valid']]
  if len(regions)>16:raise ValueError('tone capacity')
  programs[new*16:new*16+5]=bytes([len(regions),127,priority,0,64])
  used=set()
  for j,r in enumerate(regions):
   lo,hi=r['key_low'],r['key_high'];keys=set(range(lo,hi+1))
   if not 0<=lo<=hi<=127 or keys&used:raise ValueError('overlapping tone ranges')
   used|=keys;s=r['sample_id']
   if s not in params:raise ValueError('unplanned sample')
   a,b=params[s]
   tone=bytearray(32);tone[:8]=bytes([priority,0,127,64,60,0,lo,hi]);tone[12:14]=bytes([12,12]);struct.pack_into('<4H',tone,16,a,b,new,s+1)
   tones[(new*16+j)*32:(new*16+j+1)*32]=tone;nt+=1
  mapping.append(dict(source_program=old,channel=ch,vab_program=new))
 vh_size=32+len(programs)+len(tones)+512
 header=struct.pack('<4sIIIHHHHBBBBI',b'pBAV',7,0,vh_size+len(adpcm),0xeeee,len(pairs),nt,len(samples),127,64,0,0,0xffffffff)
 vh=header+programs+tones+struct.pack('<256H',*(sizes+[0]*(256-len(sizes))))
 return vh,dict(status='staging_only_requires_per_note_shadow_overrides',program_map=mapping,programs=len(pairs),tones=nt,samples=len(samples),vh_bytes=len(vh),vb_bytes=len(adpcm),priority=priority,required_overrides=['source gain/pan','compensated pitch/bend/LFO','per-key envelope','voice ownership before every active update'],reverb='disabled in staging; DSP equivalence unresolved')

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));p.add_argument('--priority',type=int,required=True);a=p.parse_args();package=a.root/'private/converted_mio_trial';out=a.root/'private/vab_staging';out.mkdir(exist_ok=True)
 _,events,ins=load_package(package,(a.root/'private/inputs/ss-f/files/BGM.BIN').read_bytes());env=json.loads((a.root/'private/ss_envelope_compact.json').read_text());vb=(package/'samples.adpcm').read_bytes();vh,report=build(events,ins,vb,env,a.priority)
 (out/'trial.vh').write_bytes(vh);(out/'trial.vb').write_bytes(vb);report['sha256']={k:hashlib.sha256(v).hexdigest() for k,v in [('vh',vh),('vb',vb)]};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='program_map'}))
if __name__=='__main__':main()
