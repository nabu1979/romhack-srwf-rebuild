"""Explicit rational-resampling alternative to large exact-period loop expansion.
Self-authored planning/PCM helper, never silently applied by another converter.
A resampled loop has L'=round(L/28)*28 frames. Ratio r=L'/L changes the
stored PCM clock; compensate each SPU pitch by multiplying by r. Register
quantization and linear interpolation are lossy. No original-driver guarantee.
"""
from fractions import Fraction
import math

def plan_loop(frame_count,start,end,max_bytes):
 if not all(isinstance(x,int) for x in (frame_count,start,end,max_bytes)) or not 0<=start<end<=frame_count:raise ValueError('invalid loop geometry')
 period=end-start;newperiod=max(28,((period+14)//28)*28);ratio=Fraction(newperiod,period)
 # ceil(start*r / 28), using exact integers.
 entry=((start*ratio.numerator+28*ratio.denominator-1)//(28*ratio.denominator))*28
 total=entry+newperiod;size=total//28*16
 if size>max_bytes:raise ValueError(f'planned {size} bytes exceeds budget {max_bytes}')
 return dict(original_frames=frame_count,original_loop_start=start,original_loop_end=end,original_period_frames=period,ratio_numerator=ratio.numerator,ratio_denominator=ratio.denominator,resampled_loop_start=entry,resampled_loop_frames=newperiod,total_frames=total,adpcm_bytes=size,pitch_compensation_ratio=float(ratio),resampling_required=ratio!=1,leading_silence_frames=0,decoder_loop_entry_filter_required=0)

def corrected_pitch(plan,key,unity_key,fine_tune_cents=0,base_rate=44100):
 if not all(math.isfinite(x) for x in [key,unity_key,fine_tune_cents,base_rate]) or base_rate<=0:raise ValueError('nonfinite pitch')
 ratio=plan['ratio_numerator']/plan['ratio_denominator'];original=base_rate/44100*2**((key-unity_key+fine_tune_cents/100)/12)
 ideal_register=4096*original*ratio
 if not 1<=ideal_register<=16384:raise ValueError('corrected pitch outside supported nonzero SPU range')
 register=math.floor(ideal_register+.5)
 error=1200*math.log2(register/ideal_register)
 return dict(register=register,ideal_register=ideal_register,error_cents=error,original_frame_rate_ratio=original,compensated_frame_rate_ratio=register/4096,original_period_seconds=plan['original_period_frames']/(44100*original),quantized_period_seconds=plan['resampled_loop_frames']/(44100*register/4096))

def source_position(plan,t):
 """Exact rational phase in original waveform for stored integer output frame t."""
 r=Fraction(plan['ratio_numerator'],plan['ratio_denominator']);x=Fraction(t)/r;s=plan['original_loop_start'];length=plan['original_period_frames']
 return x if x<s else s+(x-s)%length

def resample_loop(pcm,plan):
 """Explicit opt-in linear PCM resampling; output is float, not encoded ADPCM.
Synthetic tests only until target identity/conversion are authorized.
"""
 if len(pcm)!=plan['original_frames']:raise ValueError('PCM geometry mismatch')
 if any(not math.isfinite(x) or not -32768<=x<=32767 for x in pcm):raise ValueError('PCM invalid')
 start=plan['original_loop_start'];end=plan['original_loop_end'];out=[]
 for t in range(plan['total_frames']):
  x=source_position(plan,t);i=x.numerator//x.denominator;frac=float(x-i);j=i+1
  if j>=end:j=start
  out.append(pcm[i]*(1-frac)+pcm[j]*frac)
 return out
