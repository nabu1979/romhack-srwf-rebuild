#!/usr/bin/env python3
"""Read-only representative conversion audit; exports aggregates, never assets.
Models are explicit; counts do not certify perceived or physical-hardware fidelity.
"""
import argparse,hashlib,json,math
from pathlib import Path
from ss_envelope_plan import source_pitch_register
from ss_reference_envelope import key_scale

def summary(values):
 a=sorted(abs(x) for x in values)
 return {'count':len(a),'mean_absolute':sum(a)/len(a) if a else 0,'maximum_absolute':max(a,default=0)}

def audit(root):
 p=root/'private';load=lambda n:json.loads((p/n).read_text())
 sem=load('ss_control_semantics.json');tables=load('native_trial_data/source_tables.json');events=load('converted_mio_trial/events.json')
 driver=(p/'inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 if hashlib.sha256(driver).hexdigest()!=sem['driver_sha256']:raise ValueError('driver identity mismatch')
 notes={n['event_order']:n for n in events['notes']};snap={n['event_order']:n for n in sem['note_snapshots']}
 regions={r['sample_id']:r for r in tables['regions']};fits={(r['sample_id'],r['key']):r for r in tables['key_envelopes']}
 onset_changed=set();bend_changed=set();comparisons=0;pitcherrors=[]
 def check(order,bend,changed):
  nonlocal comparisons
  n=notes[order];r=regions[n['sample_id']];f=fits[n['sample_id'],n['key']]
  reg=source_pitch_register(driver,n['key'],r['unity_key'],round(r['fine_tune_cents']*256/100),round(bend*256))
  comparisons+=1
  if key_scale(reg,r['envelope']['key_rate_scale'])!=key_scale(f['source_pitch_register'],r['envelope']['key_rate_scale']):changed.add(order)
 for order,s in snap.items():check(order,s['bend_semitones'],onset_changed)
 for c in sem['controls']:
  if c['type']=='bend':
   for order,bend in c.get('active_note_semitones',{}).items():check(int(order),bend,bend_changed)
 metrics={}
 for stage in ['attack','sustain','release']:
  rows=[r['native_timing_fit'][stage]for r in fits.values() if r['native_timing_fit'][stage]['target_s'] is not None]
  metrics[stage]={'unique_key_fits':len(rows),'error_seconds':summary([r['error_s']for r in rows]),'error_percent':summary([r['error_percent']for r in rows])}
 codec=load('audit_codec_per_sample.json');pitch=load('trial_pitch_audit.json');retime=load('native_trial_data/manifest.json')
 lfo_notes=[n for n in snap.values()if n['hardware_lfo']['pitch_depth_code']or n['hardware_lfo']['amp_depth_code']]
 return {'schema':1,'scope':'Representative record31, current production tables, static/model audit; no new media or audible-improvement claim',
 'source_driver_sha256':sem['driver_sha256'],'production_table_sha256':hashlib.sha256((p/'native_trial_data/source_tables.json').read_bytes()).hexdigest(),
 'notes':len(notes),'unresolved_note_snapshots':len(set(notes)-set(snap)),
 'timing':{'mean_native_rate_correction_already_applied':True,'maximum_onset_rounding_error_frames':retime['maximum_onset_rounding_error_frames'],'remaining':'PS scheduling granularity, source ISR phase and serialized dispatch; not nominal-tempo correction again'},
 'onset_pitch_cents':{k:pitch[k]for k in ['mean_abs_cents','max_abs_cents']},
 'codec_snr_db_range':[min(r['snr_db']for r in codec),max(r['snr_db']for r in codec)],
 'static_eg':{'source_pitch_scale_comparisons':comparisons,'onset_notes_with_bend_scale_mismatch':len(onset_changed),'held_notes_with_bend_scale_mismatch':len(bend_changed),'fit_threshold_errors':metrics,'limits':'Reference-core key scale only; no hardware envelope capture; fixed threshold matches do not prove full-curve equivalence'},
 'lfo':{'notes_in_lfo_capable_regions':len(lfo_notes),'common_phase_runtime':True,'runtime_frequency_hz':26415*1e6/(2**32),'source_declared_hz':6.15,'limits':'Capability count not enabled-note count; CC1 gating and release tails differ from simple event count; 60Hz updates and common phase remain approximation'},
 'decision':'Conversion improvement remains possible: multi-stage envelope shape and LFO/dispatch fidelity remain distinct from already-corrected rate and small onset tuning error. Do not retune accepted media from aggregate metrics alone.'}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path('.'));a.add_argument('--out',type=Path,required=True);o=a.parse_args();j=audit(o.root);o.out.write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j,indent=2))
