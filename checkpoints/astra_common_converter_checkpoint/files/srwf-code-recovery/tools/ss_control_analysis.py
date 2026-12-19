#!/usr/bin/env python3
"""Primary-document-backed field/timing analysis. Does not modify converted assets.
Hardware register fields are decoded separately from the driver's custom flags.
No unverified envelope-rate or volume-law approximation is emitted as exact.
"""
import argparse,collections,hashlib,json,struct
from pathlib import Path
from fractions import Fraction
from pack_trial_score import load_package
LFO_HZ=(.17,.19,.23,.27,.34,.39,.45,.55,.68,.78,.92,1.10,1.39,1.60,1.87,2.27,2.87,3.31,3.92,4.79,6.15,7.18,8.6,10.8,14.4,17.2,21.5,28.7,43.1,57.4,86.1,172.3)
PITCH_CENTS=(0,7,13.5,27,55,112,230,494)
AMP_DB=(0,.4,.8,1.5,3,6,12,24)
WAVES=('sawtooth','square','triangle','noise')
def decode_layer(data):
 if len(data)!=32:raise ValueError('need full layer')
 a,b,lfo=struct.unpack_from('>H',data,10)[0],struct.unpack_from('>H',data,12)[0],struct.unpack_from('>H',data,20)[0]
 return dict(hardware_lfo=dict(reset_on_key_on=bool(lfo&0x8000),frequency_code=lfo>>10&31,frequency_hz=LFO_HZ[lfo>>10&31],pitch_wave=WAVES[lfo>>8&3],pitch_depth_code=lfo>>5&7,pitch_depth_cents=PITCH_CENTS[lfo>>5&7],amp_wave=WAVES[lfo>>3&3],amp_depth_code=lfo&7,amp_depth_db=AMP_DB[lfo&7]),driver_flags=dict(hardware_lfo_modulation_wheel_gate=bool(data[14]&128),software_peg_enabled=bool(data[2]&128),software_plfo_enabled=bool(data[2]&64)),envelope=dict(attack=a&31,hold=bool(a&32),decay1=a>>6&31,decay2=a>>11&31,release=b&31,decay_level=b>>5&31,key_rate_scale=b>>10&15,loop_start_link=bool(b&0x4000),time_seconds_status='unresolved: requires pitch-dependent hardware rate law; no raw-bit copy to SPU'),routing=dict(effect_input_select=data[23]>>3&15,effect_input_mix_level=data[23]&7,direct_level=data[24]>>5,direct_pan=data[24]&31),total_level=data[15],velocity_table_index=data[29])

def midi_pan_to_scsp(v):
 if not 0<=v<=127:raise ValueError('invalid pan')
 return 31-v//4 if v<64 else v//4-16

def pan_gains(p):
 if not 0<=p<=31:raise ValueError('invalid SCSP pan')
 attenuation=0 if p&15==15 else 10**(-3*(p&15)/20)
 return (1.,attenuation) if p&16 else (attenuation,1.)

def bend_semitones(value,range_code):
 if not 0<=value<=127 or not 0<=range_code<=13:raise ValueError('invalid compressed bend/range')
 span=24 if range_code==13 else range_code
 return Fraction((value-64)*span,64)

def microseconds(t,tempos,ppqn):
 at=0;total=Fraction(0);last=500000
 for e in tempos:
  last=e['microseconds_per_quarter'];nxt=at+e['delta_ticks'];total+=Fraction(max(0,min(t,nxt)-at)*last,ppqn)
  if t<=nxt:return total
  at=nxt
 return total+Fraction((t-at)*last,ppqn)

def driver_v220_velocity(v, slopes, points, levels):
 """Private driver 0x3554..35fa, byte arithmetic; no VGMTrans dependency.
 Trial-supported slope encodings only; refuse other tables pending validation.
 """
 if not 0<=v<=127 or slopes!=[8,17,27,35] or points!=[0,13,64] or levels!=[68,98,113]:
  raise ValueError('unvalidated V2.20 velocity table')
 if v<=0:out=0
 elif v<=13:out=((v<<1)+68)&255
 elif v<=64:out=(((v-13)>>1)+98)&255
 else:out=(((v-64)>>2)+113)&255
 if out&128:out=0 if ((out<<1)&128) else 127
 return max(1,out&127)

def driver_v220_total_level(velocity_level, tone_tl, volume_bias, combined, sequence_volume=128):
 """Note-on TL path 0x35fc..364e; live CC7/11 reuses cached factor.
 Caller supplies sequence volume explicitly: external game command, not MIDI CC7.
 """
 if not (1<=velocity_level<=127 and 0<=tone_tl<=255 and -128<=volume_bias<=127 and 0<=combined<=127 and 0<=sequence_volume<=255):
  raise ValueError('out of driver volume range')
 base=255-tone_tl+volume_bias
 if not 0<=base<=255:raise ValueError("driver error0x88: tone TL plus volume bias out of range")
 cached=(velocity_level*base)>>8
 pre_bias=(cached*combined)>>6
 biased=max(0,min(255,pre_bias+sequence_volume-128))
 return dict(cached_velocity_tl_factor=cached,combined_channel_level=combined,pre_sequence_bias=pre_bias,scsp_total_level=255-biased)

def driver_v220_cc1_gate(v):
 if not 0<=v<=127:raise ValueError('CC1 range')
 return bool(v&64) # Actual handler 0x2cc6 differs from older published 1..127 rule.

def annotate_notes(events,instruments,decoded_regions):
 """Occurrence-ordered channel snapshots; unset state stays UNKNOWN, never guessed."""
 channels=[{'0':None,'1':None,'7':127,'10':None,'11':127,'32':None,'bend':64,'combined_volume':127} for _ in range(16)]
 witnesses=[{} for _ in range(16)];result=[]
 decoded={(r['program'],r['region_offset']):r for r in decoded_regions}
 timeline=[(n['event_order'],'note',n) for n in events['notes']]+[(e['event_order'],'control',e) for e in events['controls_and_flow']]
 for order,kind,e in sorted(timeline):
  ch=e.get('channel')
  if ch is None:continue
  if kind=='control':
   key=str(e['controller']) if e['type']=='controller' else 'bend' if e['type']=='bend' else None
   if key in channels[ch]:
    channels[ch][key]=e['value'];witnesses[ch][key]=order
    if key in ['7','11']:channels[ch]['combined_volume']=(channels[ch]['7']*channels[ch]['11'])>>7
   continue
  ins=instruments['instruments'][e['program']]
  selected=[r for r in ins['regions'] if r['valid'] and r['key_low']<=e['key']<=r['key_high']]
  if len(selected)!=1:raise ValueError('ambiguous note region')
  region=decoded[(e['program'],selected[0]['region_offset'])];state=dict(channels[ch]);mod=state['1'];pan=state['10'];bend=state['bend']
  lfo_gate=not region['driver_flags']['hardware_lfo_modulation_wheel_gate'] # Every new voice masks gated depths, independent of last CC1.
  effective_pan=region['routing']['direct_pan'] if pan is None else midi_pan_to_scsp(pan)
  snapshot=dict(event_order=order,channel=ch,program=e['program'],region_offset=selected[0]['region_offset'],tick=e['tick'],duration=e['duration'],raw_velocity=e['velocity'],channel_state=state,state_event_orders=dict(witnesses[ch]),hardware_lfo=region['hardware_lfo'],hardware_lfo_active_at_note_on=lfo_gate,envelope=region['envelope'],routing=region['routing'],total_level=region['total_level'],velocity_table_index=region['velocity_table_index'],volume_bias=ins['volume_bias'],bank0_resolved=(state['0']==0 and state['32']==0 and e['bank']==0),pan_scsp=effective_pan,pan_linear_gains=pan_gains(effective_pan),pan_origin='tone_layer_until_explicit_CC10' if pan is None else 'explicit_CC10',bend_semitones=None if bend is None else float(bend_semitones(bend,ins['pitchbend_range']&127)),gain_formula_status='NOT_IMPLEMENTED: V2.20 velocity/volume/expression law needs verification')
  result.append(snapshot)
 return result

def tests():
 d=bytearray(32);d[14]=128;d[20:22]=bytes.fromhex('5296');d[12:14]=bytes.fromhex('7c00');x=decode_layer(d)
 assert x['hardware_lfo']['frequency_hz']==6.15 and x['hardware_lfo']['pitch_wave']=='triangle' and x['hardware_lfo']['amp_depth_db']==12
 assert x['envelope']['key_rate_scale']==15 and x['envelope']['loop_start_link']
 assert bend_semitones(0,13)==-24 and bend_semitones(64,12)==0
 assert [midi_pan_to_scsp(v) for v in [0,63,64,127]]==[31,16,0,15]
 assert pan_gains(31)==(1.,0) and pan_gains(15)==(0,1.)
 assert microseconds(960,[dict(delta_ticks=480,microseconds_per_quarter=500000),dict(delta_ticks=480,microseconds_per_quarter=1000000)],480)==1500000
 fake_ins={'instruments':[{'pitchbend_range':12,'volume_bias':0,'regions':[{'valid':True,'key_low':0,'key_high':127,'region_offset':0}]}]}
 rd=decode_layer(bytes(d));rd.update(program=0,region_offset=0)
 note=dict(event_order=2,channel=0,program=0,tick=0,duration=10,key=60,velocity=80,bank=0)
 ev=dict(notes=[note,dict(note,event_order=4,tick=1)],controls_and_flow=[dict(event_order=0,channel=0,type='controller',controller=0,value=0),dict(event_order=1,channel=0,type='controller',controller=32,value=0),dict(event_order=3,channel=0,type='controller',controller=1,value=102)])
 snap=annotate_notes(ev,fake_ins,[rd]);assert snap[0]['bank0_resolved'] and snap[0]['hardware_lfo_active_at_note_on'] is False and snap[1]['hardware_lfo_active_at_note_on'] is False
 assert snap[0]['channel_state']['10'] is None and snap[0]['channel_state']['11']==127


def volume_tests():
 table=([8,17,27,35],[0,13,64],[68,98,113])
 assert [driver_v220_velocity(v,*table) for v in [0,1,13,14,64,65,127]]==[1,70,94,98,123,113,127]
 assert all(1<=driver_v220_velocity(v,*table)<=127 for v in range(128))
 assert [driver_v220_cc1_gate(v) for v in [0,1,14,63,64,102,127]]==[False,False,False,False,True,True,True]
 assert driver_v220_total_level(127,0,0,127)['scsp_total_level']==5
 assert driver_v220_total_level(127,0,0,(127*127)>>7)['scsp_total_level']==7
 assert driver_v220_total_level(127,0,0,0)['scsp_total_level']==255
 try:driver_v220_total_level(127,0,1,127)
 except ValueError:pass
 else:raise AssertionError('must reject driver error0x88')

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));a=p.parse_args();root=a.root;tests();volume_tests()
 driver=(root/'private/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 driver_hash=hashlib.sha256(driver).hexdigest()
 if driver_hash!='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8':raise ValueError('static semantics bound to a different sound driver')
 raw=(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes();manifest,events,instruments=load_package(root/'private/converted_mio_trial',raw);record=manifest['archive_record'];base=struct.unpack_from('>I',raw,16*record)[0];regions=[]
 for ins in instruments['instruments']:
  for r in ins['regions']:
   if r['valid']:
    decoded=decode_layer(raw[base+r['region_offset']:base+r['region_offset']+32]);regions.append(dict(program=ins['program'],region_offset=r['region_offset'],bend_range_code=ins['pitchbend_range']&127,bend_range_semitones=24 if (ins['pitchbend_range']&127)==13 else ins['pitchbend_range']&127,**decoded))
 controls=[];values=collections.defaultdict(set)
 for e in events['controls_and_flow']:
  if e['type'] not in ['controller','bend']:continue
  kind='CC'+str(e['controller']) if e['type']=='controller' else 'bend';values[kind].add(e['value'])
  active=[n for n in events['notes'] if n['channel']==e['channel'] and n['tick']<=e['tick']<n['tick']+n['duration'] and (n['tick']!=e['tick'] or n['event_order']<e['event_order'])]
  decoded=dict(e,kind=kind,time_microseconds=float(microseconds(e['tick'],events['tempos'],events['ppqn'])),active_gate_note_orders=[n['event_order'] for n in active],active_programs=sorted(set(n['program'] for n in active)))
  if kind=='CC1':decoded.update(hardware_lfo_gate_on=driver_v220_cc1_gate(e['value']),depth_scaling='none: actual V2.20 input bit6; active voices only, new voices reset gated depths',primary_document_discrepancy='older Sega know-how says1..127on; private V2.20 handler uses64..127')
  if kind=='CC10':decoded.update(scsp_pan=midi_pan_to_scsp(e['value']),linear_gains=pan_gains(midi_pan_to_scsp(e['value'])))
  if kind=='bend':decoded.update(compressed_bend_signed=(e['value']-64)*128,active_note_semitones={str(n['event_order']):float(bend_semitones(e['value'],instruments['instruments'][n['program']]['pitchbend_range']&127)) for n in active})
  controls.append(decoded)
 mix,vel,peg,plfo=struct.unpack_from('>4H',raw,base)
 velocity=[dict(index=j,slopes=[raw[base+o+k] for k in [0,3,6,9]],points=[raw[base+o+k] for k in [1,4,7]],levels=[raw[base+o+k] for k in [2,5,8]],exact_v220_transform='trial-specific byte-arithmetic path3536..35fa statically traced; unsupported tables refused') for j,o in enumerate(range(vel,peg,10))]
 mixers=[[dict(channel=j,return_level=raw[base+o+j]>>5,return_pan=raw[base+o+j]&31) for j in range(18)] for o in range(mix,vel,18)]
 note_snapshots=annotate_notes(events,instruments,regions)
 for n in note_snapshots:
  t=velocity[n['velocity_table_index']];level=driver_v220_velocity(n['raw_velocity'],t['slopes'],t['points'],t['levels'])
  n['velocity_table_output']=level
  n['volume_plan_at_sequence_volume_128']=driver_v220_total_level(level,n['total_level'],n['volume_bias'],n['channel_state']['combined_volume'])
  n['gain_formula_status']='V2.20 static note-on algebra; sequence volume128 is explicit trial profile assumption, not extracted game command'
  n['initial_state_profile']='fresh sequence-start command01 reset; not resume or stop-only restart'

 report=dict(driver_sha256=driver_hash,static_evidence=dict(fresh_start_reset='command01 dispatcher1b9e->1c1a, channel reset1c74..1caa',full_reset='1fe8..2066',volume_handlers='CC11=2d62,CC7=2d76;combined2d88..2d94',velocity='3536..35fa',note_tl='35fc..364e',cc1='jump table2b5c index1->2cc6; active-slot writes2cf6..2d04',note_lfo='34ae..34c0',pan='channel validbit7 at2e1c, layer fallback34da..34f6',bend='3026..30c2;range12 exact3/8 of signed14bit in1/256semitone'),note_snapshots=note_snapshots,title=manifest['title'],archive_record=record,synthetic_assertions_passed=15,regions=regions,velocity_tables=velocity,mixer_tables=mixers,controls=controls,controller_values={k:sorted(v) for k,v in values.items()},unknowns=['Actual game sequence-volume command/history (profile assumes128)','Envelope pitch-key-rate scaling and exact nonlinear time evolution','DSP program transfer function and mixer-return equivalence','Hardware LFO free-running phase when reset disabled; exact CC1 gate phase behavior','SCSP TL amplitude mapping and DSP output fidelity still require hardware-aware implementation'],known=dict(cc1='V2.20 active-slot gate uses value bit6; new note wheel-gated depths reset off; no persistent channel modulation',software_plfo='separate subsystem; disabled does not imply hardware LFO absent',pitchbend='7bit event promoted to14bit via value<<7; range code0..12 semitones,13=>24; exact driver pitch rounding remains to validate',pan='documented32stepSCSPpan decoded, not genericMIDI equal-power pan'))
 path=root/'private/ss_control_semantics.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(dict(regions=len(regions),notes_annotated=len(note_snapshots),bank0_resolved_notes=sum(n['bank0_resolved'] for n in note_snapshots),unknown_modulated_lfo_notes=sum(n['hardware_lfo_active_at_note_on'] is None for n in note_snapshots),controller_values=report['controller_values'],hardware_lfo_gated_programs=sorted(set(r['program'] for r in regions if r['driver_flags']['hardware_lfo_modulation_wheel_gate'])),active_gate_cc1_events=sum(bool(c['active_gate_note_orders']) for c in controls if c['kind']=='CC1'),active_gate_bend_events=sum(bool(c['active_gate_note_orders']) for c in controls if c['kind']=='bend'),effect_send_regions=sum(r['routing']['effect_input_mix_level']>0 for r in regions)),ensure_ascii=False))
if __name__=='__main__':main()
