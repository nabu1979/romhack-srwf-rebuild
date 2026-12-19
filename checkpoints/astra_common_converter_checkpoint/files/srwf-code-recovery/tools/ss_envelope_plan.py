#!/usr/bin/env python3
"""Self-authored trial envelope fitter. Never a hardware-fidelity certificate.
Read-only references: Sega EG manual (topology); MAME scsp.cpp (reference rate
model, not executed); psx-spx SPU envelope hardware-test documentation.
No audio generated. All fitted parameters and errors stay private.
"""
import argparse,hashlib,json,math
from pathlib import Path
from functools import lru_cache
from ss_control_analysis import microseconds
from pack_trial_score import load_package
# Numeric timing reference also published in VGMTrans SegSatInstrSet.h.
ATTACK_MS=(None,None,8100,6900,6000,4800,4000,3400,3000,2400,2000,1700,1500,1200,1000,860,760,600,500,430,380,300,250,220,190,150,130,110,95,76,63,55,47,38,31,27,24,19,15,13,12,9.4,7.9,6.8,6,4.7,3.8,3.4,3,2.4,2,1.8,1.6,1.3,1.1,.93,.85,.65,.53,.44,.40,.35,0,0)
DECAY_MS=(None,None,118200,101300,88600,70900,59100,50700,44300,35500,29600,25300,22200,17700,14800,12700,11100,8900,7400,6300,5500,4400,3700,3200,2800,2200,1800,1600,1400,1100,920,790,690,550,460,390,340,270,230,200,170,140,110,98,85,68,57,49,43,34,28,25,22,18,14,12,11,8.5,7.1,6.1,5.4,4.3,3.6,3.1)
FS=44100

def source_pitch_register(driver,key,unity,fine_units,bend_units):
 """Static driver36a0..370a table lookup, no floating-point pitch approximation."""
 pitch=fine_units+bend_units
 index=(key+96-unity+(pitch>>8))&255
 if index>=192:raise ValueError('source pitch table index out of audited range')
 packed=driver[0x3c34+index]
 octave=(packed<<7)&0x7800
 idx=(((packed<<8)|(pitch&255))&0xffe)>>1
 if idx>=1536:raise ValueError('source FNS lookup beyond octave table')
 fns=driver[0x3cf4+idx]+256*sum(idx>=x for x in [0x1ef,0x383,0x4d9])
 return octave|fns

def rate_index(reg,krs,raw):
 octave=((reg>>11&15)^8)-8
 base=0 if krs==15 else octave+2*krs+(reg>>9&1)
 return max(0,min(63,base+2*raw))

def reference_times(reg,env):
 if env['hold'] or env['loop_start_link'] or env['decay1'] or env['decay_level']:raise ValueError('trial-only topology')
 ar=rate_index(reg,env['key_rate_scale'],env['attack'])
 dr=rate_index(reg,env['key_rate_scale'],env['decay2'])
 rr=rate_index(reg,env['key_rate_scale'],env['release'])
 # Reference model initial EG383, peak1023; attacks linear amplitude, decay dB.
 # Fixed-point rate quantization and per-frame rounding intentionally not claimed exact.
 attack=None if ATTACK_MS[ar] is None else ATTACK_MS[ar]*(1023-383)/1023/1000
 decay=None if env['decay2']==0 or DECAY_MS[dr] is None else DECAY_MS[dr]/1000*20/(1023*3/32)
 release=None if DECAY_MS[rr] is None else DECAY_MS[rr]/1000*60/(1023*3/32)
 return dict(attack_index=ar,decay_index=dr,release_index=rr,attack_complete_s=attack,decay_minus20db_s=decay,release_minus60db_s=release)

@lru_cache(None)
def spu_time(shift,step,decrease,exponential,db=0):
 """Time from0 to32767 or from32767 to threshold, source-model-independent.
 Restrict shifts<=26 to avoid documented slow-counter peculiarities.
 """
 if not 0<=shift<=26 or not 0<=step<=3:raise ValueError('outside validated shift/step')
 level=32767 if decrease else 0;threshold=32767*10**(-db/20) if decrease else 32767
 frames=0;counter=0;inc=max(1,32768>>max(0,shift-11));base=(7-step)*(-1 if decrease else 1)-(1 if decrease else 0);base*=1<<max(0,11-shift)
 for _ in range(50000):
  delta=base;increment=inc
  if exponential and decrease:delta=(delta*level)>>15
  if exponential and not decrease and level>0x6000:
   if shift<10:delta//=4
   elif shift>=11:increment//=4
   else:delta//=2;increment//=2
  increment=max(1,increment)
  wait=max(1,(32768-counter+increment-1)//increment);frames+=wait;counter=(counter+wait*increment)&32767
  level=max(0,min(32767,level+delta))
  if (decrease and level<=threshold) or (not decrease and level>=threshold):return frames/FS
 raise ValueError('phase did not reach threshold')

@lru_cache(None)
def fit(target,kind):
 if target is None:
  if kind=='sustain':return dict(shift=31,step=3,exponential=False,actual_s=None,target_s=None,error_s=0,error_percent=0,meaning='hold: all-ones rate')
  raise ValueError('infinite attack/release unsupported')
 candidates=[]
 for shift in range(27):
  for step in (range(4) if kind!='release' else [0]):
   for exp in ([False,True] if kind=='attack' else [True]):
    actual=spu_time(shift,step,kind!='attack',exp,60 if kind=='release' else 20)
    candidates.append((abs(actual-target),shift,step,exp,actual))
 err,shift,step,exp,actual=min(candidates)
 return dict(shift=shift,step=step,exponential=exp,actual_s=actual,target_s=target,error_s=actual-target,error_percent=None if target==0 else (actual-target)/target*100)

def plan(times):
 a=fit(times['attack_complete_s'],'attack');s=fit(times['decay_minus20db_s'],'sustain');r=fit(times['release_minus60db_s'],'release')
 # Maximum sustain threshold and slowest decay limit any transition step.
 # First decay decrement at shift15 is8/32768; phase transition latency<=16samples.
 adsr1=(int(a['exponential'])<<15)|(a['shift']<<10)|(a['step']<<8)|(15<<4)|15
 adsr2=(int(s['exponential'])<<15)|(1<<14)|(s['shift']<<8)|(s['step']<<6)|(1<<5)|r['shift']
 return dict(adsr1=adsr1,adsr2=adsr2,decay_transition_max_delay_s=16/FS,decay_transition_max_amplitude_drop=8/32768,attack=a,sustain=s,release=r)

def tests():
 assert rate_index(0,0,20)==40 and rate_index(0x7800,0,20)==39
 assert rate_index(0x7a00,0,20)==40 and rate_index(0x7800,15,20)==40
 assert spu_time(0,0,False,False)==3/FS
 assert spu_time(0,0,True,True,60)>0
 assert fit(None,'sustain')['shift']==31
 assert abs(fit(.02,'attack')['error_s'])<.005
 assert plan(dict(attack_complete_s=0,decay_minus20db_s=None,release_minus60db_s=.1))['adsr2']&0x1fc0==0x1fc0

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));a=p.parse_args();root=a.root;tests()
 source=root/'private/ss_control_semantics.json';sem=json.loads(source.read_text());driver=(root/'private/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 if hashlib.sha256(driver).hexdigest()!=sem['driver_sha256']:raise ValueError('driver hash differs')
 _,events,ins=load_package(root/'private/converted_mio_trial',(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes());by_order={n['event_order']:n for n in events['notes']};regions={(i['program'],r['region_offset']):r for i in ins['instruments'] for r in i['regions']};notes=[]
 for n in sem['note_snapshots']:
  e=by_order[n['event_order']];r=regions[n['program'],n['region_offset']]
  pitch=source_pitch_register(driver,e['key'],r['unity_key'],round(r['fine_tune_cents']*256/100),round(n['bend_semitones']*256))
  timing=reference_times(pitch,n['envelope']);params=plan(timing)
  duration_s=float(microseconds(e['tick']+e['duration'],events['tempos'],events['ppqn'])-microseconds(e['tick'],events['tempos'],events['ppqn']))/1000000
  notes.append(dict(gate_duration_s=duration_s,sample_id=e['sample_id'],event_order=n['event_order'],program=n['program'],channel=n['channel'],region_offset=n['region_offset'],key=e['key'],source_pitch_register=pitch,reference_timing=timing,spu_approximation=params))
 groups={}
 for n in notes:
  k=(n['program'],n['region_offset']);groups.setdefault(k,[]).append(n)
 summary=[]
 for (prog,reg),ns in sorted(groups.items()):
  summary.append(dict(program=prog,region_offset=reg,notes=len(ns),pitch_range=[min(n['key'] for n in ns),max(n['key'] for n in ns)],distinct_parameter_pairs=len(set((n['spu_approximation']['adsr1'],n['spu_approximation']['adsr2']) for n in ns)),attack_index_range=[min(n['reference_timing']['attack_index'] for n in ns),max(n['reference_timing']['attack_index'] for n in ns)],max_abs_timing_error_s={phase:max(abs(n['spu_approximation'][phase]['error_s']) for n in ns) for phase in ['attack','sustain','release']}))
 compact={}
 for n in notes:
  k=(n['sample_id'],n['key']);params=n['spu_approximation'];pair=(params['adsr1'],params['adsr2'])
  if k in compact and tuple(compact[k]['adsr'])!=pair:raise ValueError('onset bend changes ADSR; per-key representation insufficient')
  compact[k]=dict(sample_id=k[0],key=k[1],program=n['program'],region_offset=n['region_offset'],adsr=list(pair))
 compact_rows=[dict(index=i,**r) for i,(_,r) in enumerate(sorted(compact.items()))]
 compact_path=root/'private/ss_envelope_compact.json'
 compact_path.write_text(json.dumps(dict(status='APPROXIMATE_REFERENCE_MODEL_NOT_HARDWARE_VALIDATED',record_layout='sample_id u8,key u8,adsr1 u16LE,adsr2 u16LE',binary_record_bytes=6,binary_total_bytes=6*len(compact_rows),records=compact_rows,limitations='See ss_envelope_plan.json; only first-traversal observed notes validated'),indent=2)+'\n')
 report=dict(compact_path=str(compact_path),compact_sha256=hashlib.sha256(compact_path.read_bytes()).hexdigest(),status='REFERENCE_MODEL_APPROXIMATION_NOT_HARDWARE_VALIDATED',input_semantics_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),synthetic_assertions_passed=8,source_rate_reference='https://github.com/mamedev/mame/blob/master/src/devices/sound/scsp.cpp',spu_reference='https://psx-spx.consoledev.net/soundprocessingunitspu/',primary_topology_reference='https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_22.htm',notes=notes,regions=summary,limitations=['Timing errors compare against an emulator reference model, not measured Saturn hardware','Attack initial amplitude0.374 reference vs SPU0: peak-time fit does not preserve complete attack shape','Sustain/release fit threshold times, not all amplitudes; SCSP reference log attenuation vs SPU quantized exponential','SCSP KRS modeled at note-on; live pitch-change envelope-rate behavior not certified','Per-note parameters may require finer VAB tone partition or direct register writes; do not silently choose one per program','Release endpoint metric is minus60dB relative to keyoff level, not SPUfullyoff; retain voice ownership until envelope finishes','No DSP, LFO, release-polyphony or game coexistence certification'])
 out=root/'private/ss_envelope_plan.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(notes=len(notes),regions=len(summary),parameter_pairs=len(set((n['spu_approximation']['adsr1'],n['spu_approximation']['adsr2']) for n in notes)),max_abs_error_s={phase:max(abs(n['spu_approximation'][phase]['error_s']) for n in notes) for phase in ['attack','sustain','release']})))
if __name__=='__main__':main()
