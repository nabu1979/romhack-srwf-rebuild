"""Self-authored PS1 SPU ADPCM analysis codec and exact-period loop planner.
References (community hardware documentation, not official Sony):
https://psx-spx.consoledev.net/soundprocessingunitspu/
https://psx-spx.consoledev.net/cdromformat/#cdrom-xa-audio-adpcm-compression
No emulated Gaussian interpolation/ADSR/SPU driver. Lossy coding, not bit-exact PCM.
"""
from math import gcd
FILTERS=((0,0),(60,0),(115,-52),(98,-55),(122,-60))
def clamp(x):return max(-32768,min(32767,x))
def validate_pcm(pcm):
 if any(not isinstance(x,int) or isinstance(x,bool) or not -32768<=x<=32767 for x in pcm):raise ValueError('PCM must be signed16 integers; clipping is never implicit')
def decode_block(block,history=(0,0)):
 if len(block)!=16:raise ValueError('block must be 16 bytes')
 shift=block[0]&15;f=block[0]>>4
 if shift>12 or f>4 or block[1]&~7:raise ValueError('unsupported header')
 a,b=FILTERS[f];old,older=history;out=[]
 for packed in block[2:]:
  for v in (packed&15,packed>>4):
   q=v if v<8 else v-16
   sample=clamp((q<<(12-shift))+((old*a+older*b+32)>>6))
   out.append(sample);older,old=old,sample
 return out,(old,older)

def encode_block(pcm,history=(0,0),flags=0,filters=range(5)):
 if len(pcm)!=28:raise ValueError('block must have 28 frames')
 validate_pcm(pcm)
 if flags&~7:raise ValueError('invalid flags')
 allowed=tuple(filters)
 if not allowed or any(f not in range(5) for f in allowed):raise ValueError('invalid filters')
 best=None
 for f in allowed:
  a,b=FILTERS[f]
  for shift in range(13):
   step=1<<(12-shift);old,older=history;error=0;qs=[]
   for target in pcm:
    pred=(old*a+older*b+32)>>6
    q=max(-8,min(7,(target-pred+step//2)//step));sample=clamp(q*step+pred)
    error+=(target-sample)**2;qs.append(q&15);older,old=old,sample
   block=bytes([f*16+shift,flags]+[qs[i]|qs[i+1]<<4 for i in range(0,28,2)])
   candidate=(error,f,shift,block,(old,older))
   if best is None or candidate[:3]<best[:3]:best=candidate
 return best[3],best[4],best[0]

def loop_plan(frame_count,loop_start,loop_end,max_adpcm_bytes):
 if not (isinstance(frame_count,int) and 0<=loop_start<loop_end<=frame_count):raise ValueError('invalid loop geometry')
 period=loop_end-loop_start;aligned_start=(loop_start+27)//28*28;loop_frames=period//gcd(period,28)*28
 total=aligned_start+loop_frames;size=total//28*16
 if size>max_adpcm_bytes:raise ValueError(f'exact-period loop requires {size} bytes; budget {max_adpcm_bytes}')
 return dict(original_loop_start=loop_start,original_loop_end=loop_end,original_period_frames=period,loop_start_frame=aligned_start,loop_frames=loop_frames,total_frames=total,adpcm_bytes=size,loop_start_block=aligned_start//28,loop_repetitions=loop_frames//period,leading_silence_frames=0,pitch_ratio=1.0)

def prepare_loop(pcm,loop_start,loop_end,max_adpcm_bytes):
 validate_pcm(pcm);plan=loop_plan(len(pcm),loop_start,loop_end,max_adpcm_bytes)
 # Samples after original loop_end are unreachable in forward-loop playback.
 def at(t):return pcm[t] if t<loop_start else pcm[loop_start+(t-loop_start)%(loop_end-loop_start)]
 return [at(t) for t in range(plan['total_frames'])],plan

def encode_loop(pcm,loop_start,loop_end,max_adpcm_bytes):
 frames,plan=prepare_loop(pcm,loop_start,loop_end,max_adpcm_bytes);history=(0,0);out=bytearray();sse=0
 for i in range(len(frames)//28):
  flags=(4 if i==plan['loop_start_block'] else 0)|(3 if i==len(frames)//28-1 else 0)
  # First sample block also independent of hardware initial predictor history.
  filters=(0,) if i in (0,plan['loop_start_block']) else range(5)
  block,history,error=encode_block(frames[i*28:(i+1)*28],history,flags,filters);out+=block;sse+=error
 return bytes(out),dict(plan,encoding_squared_error=sse,loop_entry_filter=0)

def encode_oneshot(pcm,max_adpcm_bytes):
 validate_pcm(pcm)
 if not pcm:raise ValueError('empty sample')
 frames=list(pcm)+[0]*((-len(pcm))%28);size=(len(frames)//28+1)*16
 if size>max_adpcm_bytes:raise ValueError('sample exceeds byte budget')
 history=(0,0);out=bytearray()
 for i in range(len(frames)//28):
  b,history,_=encode_block(frames[i*28:(i+1)*28],history,filters=(0,) if i==0 else range(5));out+=b
 # Filter0 zero block, end without repeat: stop EG/voice after the sample.
 # A silent repeating tail is not equivalent: it retains allocator occupancy.
 out+=bytes([0,1])+bytes(14)
 return bytes(out),dict(original_frames=len(pcm),padded_frames=len(frames),silent_terminal_block=True,terminal_flags=1,natural_stop=True,adpcm_bytes=size)

def decode_playback(data,max_frames):
 """Bounded block/flag decoder for tests; outputs frames before interpolation."""
 if not data or len(data)%16 or max_frames<0:raise ValueError('invalid stream/budget')
 offset=0;repeat=0;history=(0,0);out=[]
 while len(out)<max_frames:
  if offset<0 or offset+16>len(data):raise ValueError('playback exits supplied sample')
  block=data[offset:offset+16];frames,history=decode_block(block,history)
  if block[1]&4:repeat=offset
  out+=frames;offset+=16
  if block[1]&1:
   if not block[1]&2:out += [0]*(max_frames-len(out));break
   offset=repeat
 return out[:max_frames]
