#!/usr/bin/env python3
"""Bounded compact score transport, NOT a playable PS1 driver.
Expanded note durations already incorporate source duration/reference opcodes.
Retains all musical controls and occurrence order; tempo precedes notes at a tick.
Loop header retains absolute start/end; runtime carry/state is not implemented.
"""
import argparse,json,struct,hashlib
from pathlib import Path
MAGIC=b'SFSC';HEADER=struct.Struct('<4s6I')
def vlq(v):
 if not 0<=v<=0xffffffff:raise ValueError('uint32 required')
 out=bytearray([v&127]);v>>=7
 while v:out.insert(0,128|(v&127));v>>=7
 return bytes(out)
def unvlq(b,p):
 v=0
 for _ in range(5):
  if p>=len(b):raise ValueError('truncated VLQ')
  c=b[p];p+=1;v=(v<<7)|(c&127)
  if v>0xffffffff:raise ValueError('VLQ overflow')
  if c<128:return v,p
 raise ValueError('VLQ too long')
def canonical(e):
 rows=[]
 for n in e['notes']:
  if n['bank']!=0:raise ValueError('unresolved bank')
  rows.append((n['tick'],n['event_order'],dict(type='note',channel=n['channel'],key=n['key'],velocity=n['velocity'],program=n['program'],sample=n['sample_id'],pitch=n['spu_pitch_register'],duration=n['duration'])))
 for c in e['controls_and_flow']:
  t=c['type']
  if t in ('duration_extension','counted_reference','rest','loop_start','loop_end'):continue
  if t not in ('controller','program','bend'):raise ValueError('unhandled event '+t)
  r=dict(type=t,channel=c['channel'],value=c['value'])
  if t=='controller':r['controller']=c['controller']
  rows.append((c['tick'],c['event_order'],r))
 tick=0
 for j,t in enumerate(e['tempos']):
  rows.append((tick,-1,dict(type='tempo',value=t['microseconds_per_quarter'])));tick+=t['delta_ticks']
 rows.sort(key=lambda x:x[:2]);return [dict(tick=t,**r) for t,_,r in rows]
def encode(e):
 rows=canonical(e);body=bytearray();last=0
 for r in rows:
  body+=vlq(r['tick']-last);last=r['tick'];t=r['type'];ch=r.get('channel',0)
  if not 0<=ch<16:raise ValueError('channel')
  if t=='note':
   if not 1<=r['pitch']<=0x3fff:raise ValueError('pitch')
   if not all(0<=r[k]<=127 for k in ('key','velocity','program')) or not 0<=r['sample']<=255 or not 0<r['duration']<=0xffffffff-r['tick']:raise ValueError('note bounds')
   body.append(0x10|ch);body+=struct.pack('<4BH',r['key'],r['velocity'],r['program'],r['sample'],r['pitch']);body+=vlq(r['duration'])
  elif t=='controller':body+=bytes([0x20|ch,r['controller'],r['value']])
  elif t=='program':body+=bytes([0x30|ch,r['value']])
  elif t=='bend':body.append(0x40|ch);body+=struct.pack('<h',r['value'])
  else:body.append(0x50);body+=struct.pack('<I',r['value'])
 start=e['loop_start_tick']
 if not e['ppqn'] or (start is not None and not 0<=start<e['end_tick']):raise ValueError('score bounds')
 start=0xffffffff if start is None else start
 return HEADER.pack(MAGIC,1,e['ppqn'],start,e['end_tick'],len(rows),len(body))+body

def decode(b):
 if len(b)<HEADER.size:raise ValueError('short header')
 magic,version,ppqn,start,end,count,size=HEADER.unpack_from(b)
 if magic!=MAGIC or version!=1 or not ppqn or len(b)!=HEADER.size+size or count>100000:raise ValueError('header')
 p=HEADER.size;tick=0;rows=[]
 def take(n):
  nonlocal p
  if p+n>len(b):raise ValueError('truncated event')
  v=b[p:p+n];p+=n;return v
 for _ in range(count):
  dt,p=unvlq(b,p);tick+=dt
  if tick>end:raise ValueError('event after loop end')
  tag=take(1)[0];kind=tag>>4;ch=tag&15
  if kind==1:
   key,velocity,program,sample,pitch=struct.unpack('<4BH',take(6));duration,p=unvlq(b,p)
   r=dict(type='note',channel=ch,key=key,velocity=velocity,program=program,sample=sample,pitch=pitch,duration=duration)
  elif kind==2:
   cc,val=take(2);r=dict(type='controller',channel=ch,controller=cc,value=val)
  elif kind==3:r=dict(type='program',channel=ch,value=take(1)[0])
  elif kind==4:r=dict(type='bend',channel=ch,value=struct.unpack('<h',take(2))[0])
  elif tag==0x50:r=dict(type='tempo',value=struct.unpack('<I',take(4))[0])
  else:raise ValueError('unknown opcode')
  rows.append(dict(tick=tick,**r))
 if p!=len(b):raise ValueError('trailing data')
 return dict(ppqn=ppqn,loop_start_tick=None if start==0xffffffff else start,end_tick=end),rows

def main():
 p=argparse.ArgumentParser();p.add_argument('events',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 if 'private' not in a.output.resolve().parts:raise ValueError('private output required')
 e=json.loads(a.events.read_text());b=encode(e);h,r=decode(b)
 if r!=canonical(e) or any(h[k]!=e[k] for k in h):raise ValueError('roundtrip mismatch')
 a.output.write_bytes(b);print(json.dumps(dict(bytes=len(b),events=len(r),sha256=hashlib.sha256(b).hexdigest(),status='transport_roundtrip_only_not_game_ready')))
if __name__=='__main__':main()
