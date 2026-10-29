"""Read-only SCSP register-event reconstruction; no RAM output.
Commit at each native-sample group end, using pinned global KeyExecute behavior.
"""
from pathlib import Path
import csv,json,hashlib,math
P=Path(__file__).resolve().parent;target=0xb000+178320;regs=[bytearray(32)for _ in range(32)];active=[False]*32;observed=[None]*32;tails=[None]*32;notes=[];changes=[];pending=False;last=None;keyexec=0
meta=json.loads((P/'record8.json').read_text());static=json.loads((P/'static-bound.json').read_text());start=meta['preroll_frames']
def word(r,o):return (r[o]<<8)|r[o+1]
def attrs(r):
 w=word(r,0);return dict(sa=((w&15)<<16)|word(r,2),lsa=word(r,4),lea=word(r,6),pitch=word(r,16),eg0=word(r,8),eg1=word(r,10),eg_bypass=bool(word(r,10)&0x8000),lfo=word(r,18),md=word(r,14),word0=w,pcm8=bool(w&16),source_control=(w>>7)&3,loop_mode=(w>>5)&3)
def flush(sample):
 global pending,keyexec
 if pending:
  keyexec+=1
  for slot,r in enumerate(regs):
   k=bool(word(r,0)&0x800);a=attrs(r)
   if k and not active[slot]:
    active[slot]=True
    if tails[slot] is not None:tails[slot]['tail_end_reason']='native_new_keyon';tails[slot]['tail_end_sample']=sample;tails[slot]=None
    if a['sa']==target:
     n=dict(slot=slot,on_sample=sample,on_relative_sample=sample-start,off_sample=None,attributes=a,observed_parameter_changes=[],release_parameter_changes=[]);notes.append(n);observed[slot]=n
   elif not k and active[slot]:
    active[slot]=False
    if observed[slot]is not None:observed[slot]['off_sample']=sample;tails[slot]=observed[slot];observed[slot]=None
 pending=False
 for slot,n in enumerate(tails):
  if n is None:continue
  a=attrs(regs[slot])
  if sample>n['off_sample']+static['release_frames']+1:
   n['tail_end_reason']='conservative_release_bound_elapsed';n['tail_end_sample']=sample;tails[slot]=None;continue
  if a['sa']!=target:
   n['tail_end_reason']='source_address_replaced';n['tail_end_sample']=sample;tails[slot]=None;continue
  diff={k:v for k,v in a.items()if k not in ('word0',)and v!=n['attributes'][k]}
  if diff and (not n['release_parameter_changes']or n['release_parameter_changes'][-1]['values']!=diff):n['release_parameter_changes'].append(dict(sample=sample,values=diff))
 for slot,n in enumerate(observed):
  if n is None:continue
  a=attrs(regs[slot]);diff={k:v for k,v in a.items()if k not in ('word0',)and v!=n['attributes'][k]}
  if diff and (not n['observed_parameter_changes']or n['observed_parameter_changes'][-1]['values']!=diff):n['observed_parameter_changes'].append(dict(sample=sample,values=diff))
with (P/'record8-registers.csv').open()as f:
 for row in csv.DictReader(f):
  sample,address,value=(int(row[k])for k in ('sample','address','value'))
  if last is not None and sample!=last:flush(last)
  last=sample
  if address>=0x400:continue
  slot=address//32;off=address%32;regs[slot][off]=value
  if off in (0,1):
   pending|=bool(word(regs[slot],0)&0x1000);regs[slot][0]&=~0x10
if last is not None:flush(last)
for n in notes:
 if n['off_sample']is not None:
  n['gate_samples']=n['off_sample']-n['on_sample'];n['gate_seconds']=n['gate_samples']/44100
  # One sample timing-quantization allowance plus interpolation guard.
  n['span_bound_bytes']=math.ceil((n['gate_samples']+1+static['release_frames'])*.25)+2
r=dict(target_sa=target,target_notes=notes,note_count=len(notes),unclosed_target_notes=sum(n['off_sample']is None for n in notes),release_bound_frames=static['release_frames'],container_available_bytes=static['available_bytes'],all_expected_pitch_7000=all(n['attributes']['pitch']==0x7000 for n in notes),keyexecute_sample_groups=keyexec,register_log_sha256=hashlib.sha256((P/'record8-registers.csv').read_bytes()).hexdigest(),limits=['Original isolated driver in pinned core; global KeyExecute reconstructed per capture native sample.','Conditional span uses observed gate + conservative source release bound, one-sample allowance and interpolation guard; no full-game universal claim.','No live emulator RAM export; only reconstructed initial image from verified source media, retained privately.'])
(P/'target-gates.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
