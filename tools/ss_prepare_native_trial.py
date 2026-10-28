#!/usr/bin/env python3
"""Private retimed SFSC and source-control data; nominal package never changed."""
import copy,json,hashlib,struct
from pathlib import Path
from fractions import Fraction
from compact_trial_score import encode,decode,canonical
from pack_trial_score import load_package
from ss_timing_analysis import native_microseconds
from ss_control_analysis import driver_v220_velocity
from ss_envelope_plan import source_pitch_register
from ss_native_timing_fit import native_timing_plan
from ss_reference_envelope import attenuation_gain
P=Path('srwf-work/private');OUT=P/'native_trial_data'
def round_fraction(x):
 # Positive round-to-nearest, ties-to-even; independent of float conversion.
 q,r=divmod(x.numerator,x.denominator)
 return q+int(2*r>x.denominator or (2*r==x.denominator and q&1))
def retime(events):
 out=copy.deepcopy(events)
 frame=lambda tick:round_fraction(native_microseconds(tick,events['tempos'],events['ppqn'])*Fraction(44100,1000000))
 for old,new in zip(events['notes'],out['notes']):
  new['tick']=frame(old['tick']);new['duration']=frame(old['tick']+old['duration'])-new['tick']
  if new['duration']<=0:raise ValueError('retiming collapsed gate')
 for old,new in zip(events['controls_and_flow'],out['controls_and_flow']):new['tick']=frame(old['tick'])
 tick=0;tempo=[]
 for t in events['tempos']:
  end=tick+t['delta_ticks'];tempo.append(dict(delta_ticks=frame(end)-frame(tick),microseconds_per_quarter=1000000));tick=end
 out.update(ppqn=44100,tempos=tempo,loop_start_tick=None if events['loop_start_tick']is None else frame(events['loop_start_tick']),end_tick=frame(events['end_tick']))
 return out,frame

def main():
 package=P/'converted_mio_trial';_,e,ins=load_package(package,(P/'inputs/ss-f/files/BGM.BIN').read_bytes());out,frame=retime(e);wire=encode(out);header,rows=decode(wire)
 assert rows==canonical(out) and all(header[k]==out[k]for k in header)
 before=canonical(e)
 assert len(before)==len(rows)
 for a,b in zip(before,rows):
  assert a['type']==b['type'] and b['tick']==frame(a['tick'])
  for k,v in a.items():
   if k not in ('tick','duration') and not(a['type']=='tempo'and k=='value'):assert b[k]==v
  if a['type']=='note':assert b['duration']==frame(a['tick']+a['duration'])-frame(a['tick'])
  if a['type']=='tempo':assert b['value']==1000000
 assert all(a['tick']<=b['tick']for a,b in zip(rows,rows[1:]))
 sem=json.loads((P/'ss_control_semantics.json').read_text());reg={(r['program'],r['region_offset']):r for r in sem['regions']};envnotes=json.loads((P/'ss_envelope_plan.json').read_text())['notes'];note_by_order={n['event_order']:n for n in e['notes']};keys={}
 for n in envnotes:
  key=(n['sample_id'],n['key']);r=keys.setdefault(key,dict(sample_id=key[0],key=key[1],program=n['program'],observed_source_pitch_registers=[]))
  if n['source_pitch_register']not in r['observed_source_pitch_registers']:r['observed_source_pitch_registers'].append(n['source_pitch_register'])
 tables=dict(programs=[],regions=[],velocity=[],key_envelopes=sorted(keys.values(),key=lambda x:(x['sample_id'],x['key'])),status='SOURCE_METADATA_PENDING_NATIVE_TIMING_FIT')
 for table in sem['velocity_tables']:
  values=[driver_v220_velocity(v,table['slopes'],table['points'],table['levels'])for v in range(128)]
  tables['velocity'].append(dict(index=table['index'],lookup=values))
 for instrument in ins['instruments']:
  program=instrument['program'];tables['programs'].append(dict(program=program,bend_range_code=instrument['pitchbend_range']&127,volume_bias=instrument['volume_bias'],portamento=instrument['portamento']))
  for r in instrument['regions']:
   decoded=reg[(program,r['region_offset'])]
   tables['regions'].append(dict(sample_id=r['sample_id'],program=program,key_low=r['key_low'],key_high=r['key_high'],unity_key=r['unity_key'],fine_tune_cents=r['fine_tune_cents'],**{k:decoded[k]for k in ['region_offset','total_level','velocity_table_index','envelope','routing','hardware_lfo','driver_flags']}))
 driver=(P/'inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 regions_by_sample={r['sample_id']:r for r in tables['regions']}
 for k in tables['key_envelopes']:
  r=regions_by_sample[k['sample_id']];k['source_pitch_register']=source_pitch_register(driver,k['key'],r['unity_key'],round(r['fine_tune_cents']*256/100),0)
  times,fit=native_timing_plan(r['envelope'],k['source_pitch_register']);k['adsr1']=fit['adsr1'];k['adsr2']=fit['adsr2'];k['native_timing_targets']=times;k['native_timing_fit']=fit
 tables['status']='NATIVE_MODEL_TIMING_ONLY_STATIC_SPU_ADSR_PROVISIONAL_NOT_SHAPE_EQUIVALENCE'
 vab=json.loads((P/'vab_staging/report.json').read_text());mapping=[[255]*16 for _ in range(12)]
 for m in vab['program_map']:mapping[m['source_program']][m['channel']]=m['vab_program']
 for n in e['notes']:assert mapping[n['program']][n['channel']]!=255
 tables['vab_program']=mapping
 tables['tl_q14']=[round(float(attenuation_gain(4*tl))/float(attenuation_gain(0))*16384)for tl in range(256)]
 ranges=sorted(set(p['bend_range_code']for p in tables['programs']));assert ranges==[2,12]
 tables['bend_ranges']=ranges;tables['bend_q12']=[[round(4096*2**(((v-64)*span/64)/12))for v in range(128)]for span in ranges]
 assert tables['tl_q14'][0]==16384 and all(row[64]==4096 for row in tables['bend_q12'])
 programs={p['program']:p for p in tables['programs']};region_rows=[]
 for r in sorted(tables['regions'],key=lambda r:r['sample_id']):
  pg=programs[r['program']];lfo=r['hardware_lfo'];waves={'sawtooth':0,'square':1,'triangle':2,'noise':3};pw=waves[lfo['pitch_wave']];aw=waves[lfo['amp_wave']];wheel=int(r['driver_flags']['hardware_lfo_modulation_wheel_gate'])
  if lfo['pitch_depth_code']or lfo['amp_depth_code']:
   if lfo['frequency_code']!=20 or lfo['pitch_depth_code']!=4 or pw==3 or aw==3:raise ValueError('LFO outside bounded nativeapprox profile')
  packed=wheel|(pw<<1)|(aw<<3)|(lfo['amp_depth_code']<<5)|(lfo['pitch_depth_code']<<8)|(lfo['frequency_code']<<11)
  assert packed<=65535 and packed>>11==lfo['frequency_code'] and (packed>>8&7)==lfo['pitch_depth_code']
  r['runtime_lfo_bits']=packed
  region_rows.append([r['total_level'],r['routing']['direct_pan'],r['routing']['direct_level'],r['program'],pg['volume_bias'],pg['bend_range_code'],packed])
 assert len(region_rows)==21 and len(tables['key_envelopes'])==125 and len(tables['velocity'])==1
 key_rows=[[r['sample_id'],r['key'],r['adsr1'],r['adsr2'],r['source_pitch_register']]for r in tables['key_envelopes']]
 def carray(typ,name,shape,values):
  def fmt(v):return '{'+','.join(fmt(x)if isinstance(x,list)else str(x)for x in v)+'}'
  return 'const '+typ+' '+name+shape+' = '+fmt(values)+';\n'
 source='#include "srwf_trial_tables.h"\n/* Private generated game-derived data. Provisional static ADSR timing fit. */\n'
 source+='typedef char region_size_must_be8[(sizeof(struct srwf_trial_region)==8)?1:-1];\n'
 source+='typedef char keyfit_size_must_be8[(sizeof(struct srwf_trial_keyfit)==8)?1:-1];\n'
 source+=carray('struct srwf_trial_region','srwf_trial_regions','[21]',region_rows)
 source+=carray('struct srwf_trial_keyfit','srwf_trial_keyfits','[125]',key_rows)
 source+=carray('uint8_t','srwf_trial_vab_program','[12][16]',mapping)
 source+=carray('uint8_t','srwf_trial_velocity','[128]',tables['velocity'][0]['lookup'])
 source+=carray('uint16_t','srwf_trial_tl_q14','[256]',tables['tl_q14'])
 source+=carray('uint8_t','srwf_trial_bend_ranges','[2]',ranges)
 source+=carray('uint16_t','srwf_trial_bend_q12','[2][128]',tables['bend_q12'])
 tables['runtime_table_payload_bytes']=21*8+125*8+12*16+128+256*2+2+2*128*2
 OUT.mkdir(parents=True,exist_ok=True)
 outputs={'srwf_trial_data.c':source.encode(),'score.sfsc':wire,'retimed_events.json':(json.dumps(out,indent=2)+'\n').encode(),'source_tables.json':(json.dumps(tables,indent=2)+'\n').encode()}
 for name,data in outputs.items():(OUT/name).write_bytes(data)
 report=dict(status='PRIVATE_DATA_PREP_ROUNDTRIP_NOT_GAME_EXECUTION',input_metadata_sha256={name:hashlib.sha256((P/name).read_bytes()).hexdigest()for name in ['ss_control_semantics.json','ss_envelope_plan.json','vab_staging/report.json','inputs/ss-f/files/SDDRVS.TSK']},input_build_manifest_sha256=hashlib.sha256((package/'build_manifest.json').read_bytes()).hexdigest(),format='SFSCv1 unchanged; sample-frame ticks with PPQN44100 and tempo1000000',header=header,runtime_table_payload_bytes=tables['runtime_table_payload_bytes'],vab_report_sha256=hashlib.sha256((P/'vab_staging/report.json').read_bytes()).hexdigest(),event_count=len(rows),note_count=len(e['notes']),controls_and_order_preserved=True,duration_rule='round(native(end)*44100)-round(native(start)*44100), rational ties-even',maximum_onset_rounding_error_frames=max(float(abs(Fraction(frame(n['tick']))-native_microseconds(n['tick'],e['tempos'],e['ppqn'])*Fraction(44100,1000000)))for n in e['notes']),outputs={k:dict(size=len(v),sha256=hashlib.sha256(v).hexdigest())for k,v in outputs.items()},limits=['No source package modifications.','Mean88sample/Q8 timing; actualISRphase/serializeddispatch/startupstalls remainapproximate.','Retimed looptempo constant1e6; repeatedbody inherits unchanged channelstate atbackend.','ADSR nowfitto native-model attackcompletion/decay20dB/release60dB, stillprovisional static timingfit; shapeerror/event400audit remainsmaterial.','Static per-key ADSR uses bend-zero sourcepitch and phasezero; livebend-dependent EG rate changes are not encoded.','Region reservedword carries source LFO fields for prototype commonphase6.15Hz approximation; not unchanged original oscillator phase/shape execution.','DSP/softwareEG runtime not implemented bytransport.'])
 (OUT/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
