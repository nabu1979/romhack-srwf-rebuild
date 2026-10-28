#!/usr/bin/env python3
"""Metadata-only source-reference release-tail allocation estimate, no new route."""
import hashlib,json,math
from pathlib import Path
from ss_control_analysis import microseconds
from ss_envelope_plan import source_pitch_register

def peak(intervals):
 points=[]
 for start,end,ident in intervals:
  if end>start:points.extend([(start,1,ident),(end,-1,ident)])
 active=set();maximum=0;at=0;ids=[]
 for t,delta,ident in sorted(points,key=lambda x:(x[0],x[1])):
  if delta<0:active.discard(ident)
  else:active.add(ident)
  if len(active)>maximum:maximum=len(active);at=t;ids=sorted(active)
 return dict(peak=maximum,time_s=at,event_orders=ids)

def main():
 assert peak([(0,1,0),(1,2,1)])['peak']==1
 assert peak([(0,2,0),(1,3,1)])['peak']==2
 root=Path('srwf-work');plan=json.loads((root/'private/ss_envelope_plan.json').read_text());ev=json.loads((root/'private/converted_mio_trial/events.json').read_text());notes={n['event_order']:n for n in ev['notes']};intervals={k:[] for k in ['gates','absolute_minus60db','relative_minus60db','sample_end_bounded_absolute','sample_end_bounded_relative']};rows=[]
 ins=json.loads((root/'private/converted_mio_trial/instruments.json').read_text());regions={(i['program'],r['region_offset']):r for i in ins['instruments'] for r in i['regions']};driver=(root/'private/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 for n in plan['notes']:
  e=notes[n['event_order']];start=float(microseconds(e['tick'],ev['tempos'],ev['ppqn']))/1e6;off=start+n['gate_duration_s'];t=n['reference_timing'];attack=t['attack_complete_s'];decay=t['decay_minus20db_s'];release=t['release_minus60db_s']
  if attack and n['gate_duration_s']<attack:attenuation=(1023-383)*(1-n['gate_duration_s']/attack)*3/32
  else:attenuation=0 if decay is None else max(0,n['gate_duration_s']-(attack or 0))/decay*20
  if release is None:raise ValueError('infinite release cannot budget')
  absolute_tail=release*max(0,60-attenuation)/60
  # 60Hz updates round tail completion upward, not down; up to16.667ms extra.
  abs_end=math.ceil((off+absolute_tail)*60)/60;rel_end=math.ceil((off+release)*60)/60
  sample_end=float('inf');region=regions[n['program'],n['region_offset']]
  if region['loop_mode']=='off':
   if region['pitch_lfo_depth']:raise ValueError('one-shot pitch LFO needs integration')
   remaining=region['pcm_frames'];at=start;reg=n['source_pitch_register']
   bends=[c for c in ev['controls_and_flow'] if c['type']=='bend' and c.get('channel')==n['channel'] and c['event_order']>n['event_order']]
   for c in bends+[None]:
    until=float('inf') if c is None else float(microseconds(c['tick'],ev['tempos'],ev['ppqn']))/1e6
    octave=((reg>>11&15)^8)-8;rate=44100*(1+(reg&1023)/1024)*2**octave
    if remaining<=max(0,until-at)*rate:sample_end=at+remaining/rate;break
    remaining-=max(0,until-at)*rate;at=until
    reg=source_pitch_register(driver,n['key'],region['unity_key'],round(region['fine_tune_cents']*256/100),(c['value']-64)*48)
  for key,end in [('sample_end_bounded_absolute',min(abs_end,sample_end)),('sample_end_bounded_relative',min(rel_end,sample_end)),('gates',off),('absolute_minus60db',abs_end),('relative_minus60db',rel_end)]:intervals[key].append((start,end,n['event_order']))
  rows.append(dict(event_order=n['event_order'],program=n['program'],key=n['key'],on_s=start,off_s=off,source_reference_keyoff_attenuation_db=attenuation,one_shot_end_s=None if math.isinf(sample_end) else sample_end,absolute_tail_s=absolute_tail,relative_tail_s=release,absolute_stop_60hz_s=abs_end,relative_stop_60hz_s=rel_end))
 report=dict(synthetic_assertions_passed=2,input_plan_sha256=hashlib.sha256((root/'private/ss_envelope_plan.json').read_bytes()).hexdigest(),status='REFERENCE_MODEL_BUDGET_NOT_HARDWARE_TRACE',scope='first sequence traversal including intro; no second-loop note onsets',peaks={k:peak(v) for k,v in intervals.items()},notes=rows,limits=['No SFX or release-tail voice-stealing assumed; compare with actual reserved budget, not automatically24','Absolute threshold is source EG attenuation only; velocity/TL/LFO excluded','sample_end_bounded estimates require runtime freeing on no-loop PCM end; other estimates deliberately retain silent voices','Relative60dB tail is conservative versus absolute threshold; both include 60Hz completion rounding','Source envelope model uncertainty retained; source keyoff duringattack modeled in internalEG domain'])
 out=root/'private/ss_envelope_voice_budget.json';out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['peaks']))
if __name__=='__main__':main()
