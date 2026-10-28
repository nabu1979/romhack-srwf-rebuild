"""Read-only parameter-model diagnostic; private source input, no media edits."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'tools'))
from ss_spu_event400_fit import phase,thresholds,FS
from ss_reference_envelope import curve,attenuation_gain
from ss_timing_analysis import native_microseconds
from ss_envelope_plan import spu_time
q=P/'private';tables=json.load(open(q/'native_trial_data/source_tables.json'));sem=json.load(open(q/'ss_control_semantics.json'));e=json.load(open(q/'converted_mio_trial/events.json'))
n=next(x for x in sem['note_snapshots'] if x['event_order']==400);k=next(x for x in tables['key_envelopes'] if x['program']==n['program'] and x['key']==60 and x['sample_id']==12)
source_event=next(x for x in e['notes'] if x['event_order']==400);assert (source_event['program'],source_event['sample_id'],source_event['key'])==(6,12,60)
a1=k['adsr1'];a2=k['adsr2'];assert (a1,a2)==(0x27ff,0xd02b)
a=((a1>>10)&31,(a1>>8)&3,bool(a1&0x8000));s=((a2>>8)&31,(a2>>6)&3,bool(a2&0x8000));r=(a2&31,0,bool(a2&0x20));assert a1&255==255 and a2&0x4000
pitch=k['source_pitch_register'];gate=round(float(native_microseconds(n['tick']+n['duration'],e['tempos'],480)-native_microseconds(n['tick'],e['tempos'],480))/1e6*FS);tl=n['volume_plan_at_sequence_volume_128']['scsp_total_level'];assert tl==44
levels,gains=curve(n['envelope'],pitch,gate+FS,gate,start_clock=0,total_level=tl);top=float(attenuation_gain(4*tl));ref=gains/top;attack_end=int(np.flatnonzero(levels==0)[0]);out=np.zeros(len(ref));ac=round(spu_time(a[0],a[1],False,a[2])*FS)
attack=phase(min(gate,ac+1),0,a[0],a[1],False,a[2]);out[:len(attack)]=attack;ds=min(gate,len(attack));de=min(gate,ds+16);out[ds:de]=1
if de<gate:out[de:gate]=phase(gate-de,32759,s[0],s[1],True,s[2])
out[gate:]=phase(len(ref)-gate,round(out[gate-1]*32767),r[0],r[1],True,r[2])
err=out-ref
report={'event_order':400,'sample':12,'program':6,'key':60,'adsr1':hex(a1),'adsr2':hex(a2),'gate_s':gate/FS,'source_tl':tl,'source_pitch_register':pitch,'source_peak_gain':top,'normalization':'Both envelope shapes divided by same source peak; no fitted scalar gain, time shift, optimization, or waveform mixing. SPU shape multiplied by same peak for absolute error.','source_attack_thresholds_s':thresholds(ref[:attack_end+1]),'production_spu_attack_thresholds_s':thresholds(out[:gate]),'source_release_thresholds_s':thresholds(ref[gate:]/ref[gate],False),'production_spu_release_thresholds_s':thresholds(out[gate:]/out[gate],False),'whole_peak_relative_rmse':float(np.mean(err**2)**.5),'attack_peak_relative_rmse':float(np.mean(err[:attack_end+1]**2)**.5),'attack_peak_relative_max_abs':float(np.max(abs(err[:attack_end+1]))),'sustain_peak_relative_rmse':float(np.mean(err[attack_end+1:gate]**2)**.5),'release_peak_relative_rmse':float(np.mean(err[gate:]**2)**.5),'absolute_gain_rmse':float(np.mean((err*top)**2)**.5),'source_sha256':{str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [q/'native_trial_data/source_tables.json',q/'native_trial_data/srwf_trial_data.c',P/'tools/ss_spu_event400_fit.py',P/'tools/ss_reference_envelope.py']},'limits':['No target SPU capture: existing parameter model only, not measured console envelope','Source global EG phase0; native mean-rate gate; phase quantization remains','Existing transparent SL15/decay15 approximation:16-frame transition/8-unit decrement','No sample/Gaussian interpolation, live controls, source LFO, reverb, voice allocation or sound loudness comparison','Production 27FF/D02B, not experimental27FF/CFAA; no search or parameter edits']}
(q/'production_event400_diagnostic.json').write_text(json.dumps(report,indent=2));np.savez(q/'production_event400_curves.npz',source=ref,production_spu=out);print(json.dumps(report,indent=2))
