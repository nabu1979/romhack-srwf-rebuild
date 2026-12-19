"""Bounded register-observed feature windows, not a complete SCSP voice oracle.
Global KYONEX commits are grouped by native sample, as in prior record8 audit.
No runtime RAM export; only already-authorized isolated-source register CSV.
"""
from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parent
TARGETS={7:[0xb000+151832],8:[0xb000+178320],9:[0xb000+952,0xb000+67682],14:[0xb000+109850],61:[0xb000+13194]}
def word(r,o):return (r[o]<<8)|r[o+1]
def attrs(r):
 w=word(r,0)
 return dict(sa=((w&15)<<16)|word(r,2),lsa=word(r,4),lea=word(r,6),pitch=word(r,16),eg0=word(r,8),eg1=word(r,10),lfo=word(r,18),modulation=word(r,14),pcm8=bool(w&16),source_control=(w>>7)&3,loop_mode=(w>>5)&3)
def run(record):
 p=P/f'record-{record}';meta=json.loads((p/'harness.json').read_text());start=meta['preroll_frames'];regs=[bytearray(32)for _ in range(32)];active=[False]*32;live=[None]*32;identities=[None]*32;notes=[];pending=False;last=None;execs=0
 def selected(a):return a['sa']in TARGETS[record] and (record!=7 or a['pitch']==0x110a)
 def flush(sample):
  nonlocal pending,execs
  if not pending:return
  execs+=1
  for slot,r in enumerate(regs):
   k=bool(word(r,0)&0x800);a=attrs(r);identity=(a['sa'],a['lea'],a['lsa'])
   if live[slot] is not None and (not k or identity!=identities[slot]):
    live[slot]['gate_end_seconds']=(sample-start)/44100;live[slot]['end_reason']='KYONB_cleared'if not k else'source_address_geometry_changed';live[slot]=None
   # Parameter changes alone are not all retriggers; pitch may be live bend.
   # New target observations can begin on an on transition or changed sample.
   new=k and (not active[slot] or identity!=identities[slot])
   if new and selected(a):
    n=dict(slot=slot,onset_seconds=(sample-start)/44100,gate_end_seconds=None,attributes=a);notes.append(n);live[slot]=n
   active[slot]=k;identities[slot]=identity
  pending=False
 with(p/'registers.csv').open()as f:
  for row in csv.DictReader(f):
   sample,address,value=(int(row[k])for k in('sample','address','value'))
   if last is not None and sample!=last:flush(last)
   last=sample
   if address>=0x400:continue
   slot=address//32;off=address%32;regs[slot][off]=value
   if off in(0,1):
    pending|=bool(word(regs[slot],0)&0x1000);regs[slot][0]&=~0x10
 if last is not None:flush(last)
 r=dict(record=record,scope='Finite isolated source register observations; not physical target timing',observed_feature_notes=len(notes),observed_source_windows=notes,keyexecute_groups=execs,register_csv_sha256=hashlib.sha256((p/'registers.csv').read_bytes()).hexdigest(),limits=['KYONB/globalKYONEX reconstruction does not observe internal envelope or physical-onestate; same-identical-tuple retriggers could be missed','Gate ends are source register gate commands, not audible sample silence','Target capture feature coverage requires shift-aligned interval inclusion; it is not pervoice equality'])
 (p/'feature-coverage.json').write_text(json.dumps(r,indent=2)+'\n');print(record,len(notes),[(round(n['onset_seconds'],3),None if n['gate_end_seconds']is None else round(n['gate_end_seconds'],3))for n in notes[:12]])
for record in TARGETS:run(record)
