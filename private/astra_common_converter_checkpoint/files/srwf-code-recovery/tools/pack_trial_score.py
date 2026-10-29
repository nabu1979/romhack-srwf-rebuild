#!/usr/bin/env python3
"""Fail-closed compiler assessment for identity-verified private trial assets.
Default writes a refusal report only. Explicit diagnostic mode may emit a finite
notes-only relocatable first-pass score; never labels it game-ready. Struct wire
layouts are LE event=12, sample=8, spu_note=24 bytes (C layout must be asserted).
"""
import argparse,collections,hashlib,json,struct
from pathlib import Path
from trial_identity import require_identity

def sha(b):return hashlib.sha256(b).hexdigest()
def load_package(package,archive):
 m=json.loads((package/'build_manifest.json').read_text())
 required={'identity_record.json','samples.adpcm','instruments.json','events.json'}
 if not required<=m['outputs'].keys():raise ValueError('missing package outputs')
 for name in required:
  v=m['outputs'][name];d=(package/name).read_bytes()
  if len(d)!=v['size'] or sha(d)!=v['sha256']:raise ValueError('package hash mismatch: '+name)
 identity=json.loads((package/'identity_record.json').read_text());record=require_identity(identity,archive)
 if record!=m['archive_record'] or identity['trial']['source_archive_sha256']!=m['input_sha256']['bgm']:raise ValueError('identity mismatch')
 if sha((package/'identity_record.json').read_bytes())!=m['identity_record_sha256']:raise ValueError('identity hash mismatch')
 return m,json.loads((package/'events.json').read_text()),json.loads((package/'instruments.json').read_text())

def assess(events,instruments):
 controls=collections.Counter();examples={}
 for e in events['controls_and_flow']:
  if e['type'] in ['controller','bend','pressure']:
   key='CC'+str(e['controller']) if e['type']=='controller' else e['type'];controls[key]+=1;examples.setdefault(key,dict(offset=e['offset'],tick=e['tick'],event_order=e['event_order'],channel=e.get('channel'),value=e.get('value')))
 notes=events['notes'];loop_start=events.get('loop_start_tick');loop_end=events['end_tick']
 carry=[n['event_order'] for n in notes if n['tick']+n['duration']>loop_end]
 sourceorder=[x['event_order'] for x in notes+events['controls_and_flow']]
 if len(sourceorder)!=len(set(sourceorder)):raise ValueError('duplicate occurrence order')
 if len(notes)>65536:raise ValueError('opaque note id capacity exceeded')
 for n in notes:
  if n['tick']<0 or n['duration']<0 or n['tick']+n['duration']>0xffffffff:raise ValueError('tick out of range')
  if not 0<=n['sample_id']<len(instruments['samples']) or not 1<=n['spu_pitch_register']<=0x3fff:raise ValueError('invalid note sample/pitch')
 plans={
 'CC0':'Track bank selection; verify driver interpretation rather than discard.',
 'CC32':'Verify selected bank remains resolved; update channel bank state.',
 'CC1':'Implement SCSP modulation/LFO equivalent or explicitly approve approximation.',
 'CC7':'Update active and future voice gain using validated SCSP volume law.',
 'CC11':'Update active/future expression with validated SCSP interaction.',
 'CC10':'Update active/future pan using validated SCSP-to-SPU stereo gain.',
 'bend':'Track channel bend and per-instrument bend range; update active voice pitches with resampling compensation.'}
 reasons=[]
 if controls:reasons.append('Runtime core lacks controller/pitch-update opcodes for present events.')
 reasons+=['SCSP ADSR/velocity/direct gain and DSP have no approved SPU mapping.','No explicit SPU allocation/voice reservation or serialized MMIO sink.','Core OFF immediately frees voice: release-tail ownership is not accounted for.']
 if loop_start is not None:reasons.append('Song-loop tempo state, note-ID reuse and note/release carry require explicit scheduling validation.')
 return dict(status='compile_refused_not_game_ready',unsupported_event_counts=dict(controls),first_unsupported_examples=examples,implementation_plan={k:plans.get(k,'Implement source semantics before compilation.') for k in controls},blocking_reasons=reasons,note_count=len(notes),sample_count=len(instruments['samples']),event_count_estimate=2*len(notes)+len(events['tempos'])+1,wire_layout_bytes=dict(event=12,sample=8,spu_note=24),main_ram_table_estimate=(2*len(notes)+len(events['tempos'])+1)*12+len(notes)*24+len(instruments['samples'])*8,spu_sample_bytes=instruments['spu_bank_size'],loop_start_tick=loop_start,loop_end_tick=loop_end,notes_crossing_loop_end=carry,tempo_loop_relative_offset=events['tempo_loop_relative_offset'])

def diagnostic(events,instruments,params):
 """Explicit finite first-pass only; no repeated-song loop, no automation."""
 left,right,adsr1,adsr2=params
 if not all(0<=v<=65535 for v in params):raise ValueError('diagnostic register outside uint16')
 timeline=[];nt=[];samples=instruments['samples'];tick=0
 for i,t in enumerate(events['tempos']):
  if t['microseconds_per_quarter']<=0:raise ValueError('zero tempo')
  timeline.append((tick,-2,i,dict(tick=tick,arg=t['microseconds_per_quarter'],note=0,op=3)));tick+=t['delta_ticks']
 for noteid,n in enumerate(events['notes']):
  s=samples[n['sample_id']];nt.append(struct.pack('<III5H2x',s['bank_offset'],s['adpcm_size'],s['bank_offset']+s['loop_relative_byte_offset'],left,right,n['spu_pitch_register'],adsr1,adsr2))
  timeline.append((n['tick'],0,n['event_order'],dict(tick=n['tick'],arg=n['sample_id'],note=noteid,op=1)))
  # Synthetic OFF precedes equal-tick ON; zero-duration OFF follows its own ON.
  priority=1 if n['duration']==0 else -1
  timeline.append((n['tick']+n['duration'],priority,n['event_order'],dict(tick=n['tick']+n['duration'],arg=noteid,note=0,op=2)))
 timeline.sort(key=lambda v:v[:3]);final=max([events['end_tick']]+[v[0] for v in timeline]);ordered=[v[3] for v in timeline]+[dict(tick=final,arg=0,note=0,op=5)]
 return dict(events=b''.join(struct.pack('<IIHBB',e['tick'],e['arg'],e['note'],e['op'],0) for e in ordered),notes=b''.join(nt),samples=b''.join(struct.pack('<II',s['bank_offset'],s['adpcm_size']) for s in samples)),ordered

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));p.add_argument('--package',type=Path,default=Path('srwf-work/private/converted_mio_trial'));p.add_argument('--output',type=Path,default=Path('srwf-work/private/score_assessment'));p.add_argument('--diagnostic-notes-only',action='store_true');p.add_argument('--diagnostic-registers',nargs=4,type=lambda s:int(s,0),metavar=('LEFT','RIGHT','ADSR1','ADSR2'));a=p.parse_args()
 if not a.output.resolve().is_relative_to(a.root.resolve()/'private'):raise ValueError('private output required')
 m,e,i=load_package(a.package,(a.root/'private/inputs/ss-f/files/BGM.BIN').read_bytes());r=assess(e,i);a.output.mkdir(parents=True,exist_ok=True)
 r['source_build_manifest_sha256']=sha((a.package/'build_manifest.json').read_bytes())
 if a.diagnostic_notes_only:
  if a.diagnostic_registers is None:raise ValueError('diagnostic register choices must be explicit')
  data,ordered=diagnostic(e,i,a.diagnostic_registers)
  for name,b in data.items():(a.output/(name+'.bin')).write_bytes(b)
  r.update(status='diagnostic_first_pass_only_not_game_ready',omissions=['ALL source controller/bend automation','ALL source envelope/DSP/direct-gain semantics','Song repetition and loop carry'],relocation='sample and repeat addresses are BANK-RELATIVE, NOT usable hardware addresses; add verified reserved base before use',diagnostic_registers=a.diagnostic_registers,diagnostic_outputs={name:dict(bytes=len(b),sha256=sha(b)) for name,b in data.items()},compiled_event_count=len(ordered))
 (a.output/'assessment.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ['implementation_plan','first_unsupported_examples','notes_crossing_loop_end']},ensure_ascii=False))
 if not a.diagnostic_notes_only:raise SystemExit(2)
if __name__=='__main__':main()
