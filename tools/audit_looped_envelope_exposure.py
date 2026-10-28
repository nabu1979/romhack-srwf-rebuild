"""Median-gate probe per looping sample; not a whole-song audible-error metric."""
import json,collections,hashlib
from pathlib import Path
import numpy as np
from ss_reference_envelope import curve,attenuation_gain
from ss_spu_event400_fit import phase,FS
from ss_envelope_plan import spu_time
P=Path(__file__).resolve().parents[1];q=P/'private'
def run():
 load=lambda p:json.loads((q/p).read_text())
 T=load('native_trial_data/source_tables.json');E=load('native_trial_data/retimed_events.json');S=load('ss_control_semantics.json');I=load('converted_mio_trial/instruments.json')
 K={(k['sample_id'],k['key']):k for k in T['key_envelopes']};snap={n['event_order']:n for n in S['note_snapshots']};groups=collections.defaultdict(list)
 for n in E['notes']:groups[n['sample_id']].append(n)
 rows=[]
 for sample in I['samples']:
  if sample['source_geometry'][-1]!='forward':continue
  sid=sample['sample_id'];group=sorted(groups[sid],key=lambda n:n['duration']);n=group[len(group)//2];s=snap[n['event_order']];k=K[sid,n['key']];gate=n['duration'];tl=s['volume_plan_at_sequence_volume_128']['scsp_total_level'];a1=k['adsr1'];a2=k['adsr2'];tail=FS
  levels,g=curve(s['envelope'],k['source_pitch_register'],gate+tail,gate,total_level=tl);peak=float(attenuation_gain(4*tl));ref=g/peak;out=np.zeros(len(ref))
  a=((a1>>10)&31,(a1>>8)&3,bool(a1&0x8000));sus=((a2>>8)&31,(a2>>6)&3,bool(a2&0x8000));rel=(a2&31,0,bool(a2&0x20));ac=round(spu_time(a[0],a[1],False,a[2])*FS)
  attack=phase(min(gate,ac+1),0,a[0],a[1],False,a[2]);out[:len(attack)]=attack;ds=min(gate,len(attack));de=min(gate,ds+16);out[ds:de]=1
  if de<gate:out[de:gate]=phase(gate-de,32759,sus[0],sus[1],True,sus[2])
  out[gate:]=phase(tail,round(out[gate-1]*32767),rel[0],rel[1],True,rel[2])
  rows.append({'sample_id':sid,'program':n['program'],'notes_using_sample':len(group),'probe_event_order':n['event_order'],'gate_s':gate/FS,'source_tl':tl,'held_curve_peak_relative_rmse':float(np.mean((out[:gate]-ref[:gate])**2)**.5),'tail1s_peak_relative_rmse':float(np.mean((out[gate:]-ref[gate:])**2)**.5),'source_gate_end_relative':float(ref[gate-1]),'spu_gate_end_relative':float(out[gate-1])})
 return {'scope':'Median gate per looping sample, actual production ADSR versus source-core scalar model; no sample waveform, pan, DSP, concurrent controls, voice limits, or native SPU capture. Not whole-song loudness/perceptual ranking.','rows':rows,'source_hashes':{n:hashlib.sha256((q/n).read_bytes()).hexdigest() for n in ['native_trial_data/source_tables.json','native_trial_data/retimed_events.json','ss_control_semantics.json']},'no_media_changes':True}
if __name__=='__main__':
 j=run();(P/'manifests/looped-envelope-exposure.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j,indent=2))
