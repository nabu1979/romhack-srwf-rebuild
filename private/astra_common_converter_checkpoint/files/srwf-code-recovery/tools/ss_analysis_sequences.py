#!/usr/bin/env python3
"""Self-authored bounded Saturn sequence fingerprint inspector, not an audio converter.
Format reference (read, never executed): VGMTrans SegSatSeq.cpp, zlib-licensed,
https://github.com/vgmtrans/vgmtrans/blob/master/src/main/formats/SegSat/SegSatSeq.cpp
Outputs private note metadata only; no title assignment. Stops after first forever-loop
traversal. Unknown/ambiguous opcodes and nested/cyclic counted calls fail closed.
"""
import argparse,collections,hashlib,json,struct
from pathlib import Path
class ParseError(Exception):pass

def parse_stream(data, start=0, end=None, budget=1000000):
 end=len(data) if end is None else end
 pos=start;tick=0;dur_extra=0;remaining=0;ret=None;forever=None;forever_tick=None
 programs=[0]*16;banks=[0]*16;notes=[];events=[];counts=collections.Counter();seen=set()
 def read(n):
  nonlocal pos
  if pos<start or pos+n>end:raise ParseError('out-of-bounds event payload')
  v=data[pos:pos+n];pos+=n;return v
 try:
  for _ in range(budget):
   state=(pos,remaining,ret,forever,dur_extra)
   if state in seen:raise ParseError('cyclic control flow before a recognized terminator')
   seen.add(state)
   off=pos;s=read(1)[0];counts[f'{s:02x}']+=1;ch=s&15;typ=None;extra={}
   if s<0x80:
    if s&0x10:raise ParseError('unknown note flag 0x10')
    key,vel,duration,delta=read(4)
    if key>127 or vel>127:raise ParseError('note data exceeds 7 bits')
    duration+=((s&0x40)<<2)+dur_extra;dur_extra=0;tick+=delta|((s&0x20)<<3)
    note=dict(event_order=_,offset=off,tick=tick,channel=ch,key=key,velocity=vel,duration=duration,program=programs[ch],bank=banks[ch]);notes.append(note);typ='note'
   elif s&0xf0==0xb0:
    ctl,value,delta=read(3)
    if ctl>127:raise ParseError('controller exceeds 7 bits')
    tick+=delta|((value&128)<<1);value&=127
    if ctl==32:banks[ch]=value
    typ='controller';extra=dict(channel=ch,controller=ctl,value=value)
   elif s&0xf0 in (0xc0,0xd0,0xe0):
    value,delta=read(2)
    if value>127:raise ParseError('ambiguous high-bit program/pressure/bend data')
    tick+=delta;typ={0xc0:'program',0xd0:'pressure',0xe0:'bend'}[s&0xf0]
    if typ=='program':programs[ch]=value
    extra=dict(channel=ch,value=value)
   elif s==0x81:
    if remaining:raise ParseError('nested counted reference unsupported')
    hi,lo,count=read(3);target=start+(hi<<8|lo)
    if not count:raise ParseError('zero-count reference undefined')
    if not start<=target<end:raise ParseError('counted reference target out of bounds')
    remaining=count;ret=pos;pos=target;typ='counted_reference';extra=dict(target=target,count=count)
   elif s==0x82:
    tick+=read(1)[0]
    if remaining:raise ParseError('forever-loop marker inside counted reference')
    if forever is None:forever=pos;forever_tick=tick;typ='loop_start'
    else:
     events.append(dict(event_order=_,offset=off,tick=tick,type='loop_end',target=forever))
     return dict(status='validated_first_loop',notes=notes,events=events,opcode_counts=dict(counts),end_tick=tick,loop_start_tick=forever_tick,loop_start_offset=forever,terminal_offset=off)
   elif s==0x83:
    if remaining or dur_extra:raise ParseError('end with pending reference/duration')
    return dict(status='validated_end',notes=notes,events=events,opcode_counts=dict(counts),end_tick=tick,terminal_offset=off)
   elif s in (0x87,0x88,0x89,0x8a,0x8b):
    dur_extra+={0x87:256,0x88:512,0x89:2048,0x8a:4096,0x8b:8192}[s];typ='duration_extension'
   elif s in (0x8c,0x8d,0x8e,0x8f):
    tick+={0x8c:256,0x8d:512,0x8e:2048,0x8f:4096}[s];typ='rest'
   else:raise ParseError(f'unsupported opcode 0x{s:02x}')
   if typ!='note':events.append(dict(event_order=_,offset=off,tick=tick,type=typ,**extra))
   if s&0xf0!=0x80 and remaining:
    remaining-=1
    if not remaining:pos=ret;ret=None
  raise ParseError('event budget exhausted')
 except ParseError as err:
  return dict(status='unsupported',error=str(err),error_offset=off if 'off' in locals() else pos,notes=notes,events=events,opcode_counts=dict(counts),end_tick=tick)

def selftest():
 assert parse_stream(bytes([0,60,100,20,10,0x83]))['notes'][0]['tick']==10
 assert parse_stream(bytes([0x87,0x60,60,100,20,10,0x83]))['notes'][0]['duration']==532
 assert parse_stream(bytes([0x82,0,0,60,100,20,10,0x82,5]))['end_tick']==15
 assert parse_stream(bytes([0x84]))['status']=='unsupported'
 assert parse_stream(bytes([0,60]))['status']=='unsupported'
 # note, reference to note for one non-8x event, end
 r=parse_stream(bytes([0,60,100,20,10,0x81,0,0,1,0x83]));assert len(r['notes'])==2 and r['end_tick']==20
 assert parse_stream(bytes([0x81,0,0,1]))['status']=='unsupported'
 assert parse_stream(bytes([0xb0,7,0x80,5,0x83]))['end_tick']==261
 assert parse_stream(bytes([0xc0,0x80,0]))['status']=='unsupported'

def main():
 p=argparse.ArgumentParser();p.add_argument('bgm',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();selftest()
 d=a.bgm.read_bytes();n=struct.unpack_from('>I',d)[0]//16;results=[]
 for i in range(n):
  tone,seq,end,_=struct.unpack_from('>4I',d,i*16);count,ptr=struct.unpack_from('>HI',d,seq);assert count==1
  base=seq+ptr;ppqn,nt,normal,loop=struct.unpack_from('>4H',d,base);assert normal==8+nt*8
  r=parse_stream(d,base+normal,end);r.update(archive_record_index=i,title=None,ppqn=ppqn,sequence_offset=base)
  if r['status'].startswith('validated'):
   fp=[[x['tick'],x['channel'],x['key'],x['duration']] for x in r['notes']]
   r['note_fingerprint_sha256']=hashlib.sha256(json.dumps(fp,separators=(',',':')).encode()).hexdigest()
  results.append(r)
 out=dict(reference='VGMTrans SegSatSeq.cpp',scope='first complete traversal only; no timbre or controller sound synthesis; not title identification',synthetic_tests_passed=9,records=results)
 a.output.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
 print(collections.Counter(r['status'] for r in results))
 for r in results:
  if r['status']=='unsupported':print(r['archive_record_index'],hex(r['error_offset']),r['error'],len(r['notes']))
if __name__=='__main__':main()
