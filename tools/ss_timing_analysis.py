#!/usr/bin/env python3
"""Source Ver2.20 integer-tempo evidence; native ISR period remains a measurement gate."""
import json,hashlib,csv,collections
from pathlib import Path
from fractions import Fraction
P=Path('srwf-work/private')
def driver_increment(tempo,ppqn):
 if not 24<=ppqn<=960 or not 200000<=tempo<1500001:raise ValueError('outside driver validated tempo/header bounds')
 quotient=tempo//ppqn
 result=512000//quotient
 if quotient>65535 or result>65535:raise ValueError('68000 DIVU overflow')
 return result

def native_microseconds(tick,tempos,ppqn):
 """Fraction microseconds at measured mean native rate; NOT sample-exact scheduling.

 Uses88 SCSP samples per ISR and original Q8 tick increment. Integrates tempo
 segments, preserving nominal boundaries but not source accumulator carry,
 startup command latency, serial same-tick dispatch or occasional ISR stalls.
 44100Hz output bypasses resampling in approved core sound.cpp SOUND_FlushOutput.
 """
 if tick<0:raise ValueError('negative tick')
 if not tempos:raise ValueError('explicit source tempo map required')
 at=0;total=Fraction(0);last=None
 for segment in tempos:
  length=segment['delta_ticks']
  if length<0:raise ValueError('negative tempo segment')
  last=driver_increment(segment['microseconds_per_quarter'],ppqn)
  nxt=at+length
  total+=Fraction(max(0,min(tick,nxt)-at)*88*256*1000000,44100*last)
  if tick<=nxt:return total
  at=nxt
 return total+Fraction((tick-at)*88*256*1000000,44100*last)

def main():
 assert native_microseconds(0,[dict(delta_ticks=480,microseconds_per_quarter=500000)],480)==0
 assert native_microseconds(960,[dict(delta_ticks=480,microseconds_per_quarter=331491),dict(delta_ticks=480,microseconds_per_quarter=377358)],480)==Fraction(480*88*256*1000000,44100*742)+Fraction(480*88*256*1000000,44100*651)
 assert driver_increment(331491,480)==742
 assert driver_increment(377358,480)==651
 assert driver_increment(500000,480)==491
 try:driver_increment(1,480)
 except ValueError:pass
 else:raise AssertionError
 driver=(P/'inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 # Pin the original instructions whose integer semantics this tool describes.
 assert driver[0x4c7a:0x4c92].hex()=='302e000684c0203c0007d00080c202800000ffff2d400014'
 ev=json.loads((P/'converted_mio_trial/events.json').read_text());rows=[]
 for t in ev['tempos']:
  us=t['microseconds_per_quarter'];inc=driver_increment(us,ev['ppqn']);ideal=Fraction(us,ev['ppqn']); model=Fraction(88*1000000*256,44100*inc)
  rows.append(dict(**t,integer_us_per_tick=us//ev['ppqn'],q8_tick_increment=inc,ideal_us_per_tick=float(ideal),hypothesis_88sample_isr_us_per_tick=float(model),hypothesis_speed_change_percent=float((ideal/model-1)*100)))
 out=dict(status='INTEGER_TEMPO_ARITHMETIC_CONFIRMED_ISR_PERIOD_PENDING_CAPTURE',driver_sha256=hashlib.sha256(driver).hexdigest(),startup_code_range='0x4c7a..0x4c92',tempo_change_code_range='0x4a38..0x4a50',q8_event_accumulator_code_range='0x4a70..0x4b18',timer_reload_code_range='0x16ee..0x16f4',timer_reload_address='0x10041a',timer_reload_word='0x01d4',formula='floor(512000 / floor(tempo_microseconds_per_quarter / ppqn))',segments=rows,observed_audio_envelope_drift='host +10/+30/+50/+70/+100ms at approximate5/15/25/35/50s after initialalignment, 10ms resolution',limits=['88sample ISR model is a testable hypothesis, not measured cadence; timer reload, interrupt delay and native/output clock ratio still need capture.','native_microseconds is mean-rate timing for diagnostic rendering; preserve nominal score metadata and disclose unmodeled scheduler phase.','Integer accumulator event scheduling/tempo-boundary phase adds sub-ISR offsets not modeled here.','Command startup and output buffering delay are distinct from steady-state tempo arithmetic.'])
 capture=P/'source_reference/registers5.csv'
 if capture.exists():
  events=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(capture.open())]
  timer=[e['sample'] for e in events if e['address']==0x41a and e['value']==1]
  # The first validated sounding note lies after startup's last irregular reload.
  settled=[v for v in timer if v>=46700]
  intervals=collections.Counter(b-a for a,b in zip(settled,settled[1:]))
  assert len(settled)>2000 and set(intervals)=={88}
  first={}
  for e in events:
   if e['sample']>46700 and e['address'] in (0,32) and e['value']&0x18==0x18:
    first.setdefault(e['address']//32,e['sample'])
  assert first=={0:47883,1:47901}
  out['capture_evidence']=dict(path=str(capture.relative_to(P)),sha256=hashlib.sha256(capture.read_bytes()).hexdigest(),settled_timer_first_sample=settled[0],settled_timer_last_sample=settled[-1],settled_timer_interval_counts=dict(intervals),first_two_keyon_samples=first,first_two_keyon_separation_native_samples=18,all_timer_interval_counts=dict(collections.Counter(b-a for a,b in zip(timer,timer[1:]))))
  out['status']='INTEGER_TEMPO_AND_88_NATIVE_SAMPLE_ISR_VALIDATED_5S_CAPTURE'
  out['callable']='ss_timing_analysis.native_microseconds(tick, tempos, ppqn) -> Fraction microseconds'
  out['first_traversal_mean_rate_seconds']=float(native_microseconds(sum(e['delta_ticks'] for e in ev['tempos']),ev['tempos'],ev['ppqn']))/1000000
  out['limits'][0]='88 native-sample steady-state ISR interval is measured across the captured5s; startup has longer intervals. Approved core sound.cpp uses direct IBuffer memcpy at44100Hz, with no resampling rate conversion.'
 (P/'source_reference/timing_analysis.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
