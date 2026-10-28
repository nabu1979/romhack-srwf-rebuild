#!/usr/bin/env python3
"""Audit parsed SS notes against proposed PsyQ owner/program/key semantics.
Gate intervals only: release tails and post-loop carry need runtime validation.
No game assets emitted to repository and no audio engine is executed.
"""
import argparse,json
from pathlib import Path

def audit(events):
 notes=events['notes']; collisions=[]; bend_conflicts=[]
 for j,n in enumerate(notes):
  for m in notes[:j]:
   if (n['program'],n['key'])==(m['program'],m['key']) and max(n['tick'],m['tick'])<min(n['tick']+n['duration'],m['tick']+m['duration']):
    collisions.append(dict(a=m['event_order'],b=n['event_order'],channels=[m['channel'],n['channel']],program=n['program'],key=n['key']))
 for c in events['controls_and_flow']:
  if c['type']!='bend':continue
  active=[n for n in notes if n['tick']<=c['tick']<n['tick']+n['duration']]
  own=[n for n in active if n['channel']==c['channel']]
  programs={n['program'] for n in own}
  other=[n['event_order'] for n in active if n['channel']!=c['channel'] and n['program'] in programs]
  if other:bend_conflicts.append(dict(event_order=c['event_order'],channel=c['channel'],other_notes=other))
 return dict(scope='first-pass gate intervals only; release tails, exact equal-tick event order and loop carry not certified',same_program_key_overlaps=collisions,cross_channel_bend_conflicts=bend_conflicts,overlap_count=len(collisions),bend_conflict_count=len(bend_conflicts),program_channels={str(p):sorted({n['channel'] for n in notes if n['program']==p}) for p in sorted({n['program'] for n in notes})})

def main():
 p=argparse.ArgumentParser();p.add_argument('events',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 if 'private' not in a.output.resolve().parts:raise ValueError('private output required')
 r=audit(json.loads(a.events.read_text()));a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['same_program_key_overlaps','cross_channel_bend_conflicts']}))
if __name__=='__main__':main()
