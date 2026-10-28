#!/usr/bin/env python3
"""Read-only resource/feature census; no song identity claims or converted assets."""
import argparse,collections,hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect,polyphony
from ss_analysis_sequences import parse_stream
from spu_loop_resample import plan_loop,corrected_pitch
SOURCE='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
def audit(data):
 if hashlib.sha256(data).hexdigest()!=SOURCE:raise ValueError('reviewed SS F revision required')
 rows=[]
 for ordinal in range(struct.unpack_from('>I',data)[0]//16):
  t,s,d,e=struct.unpack_from('>4I',data,ordinal*16);bank=inspect(data[t:s]);count,ptr=struct.unpack_from('>HI',data,s)
  if count!=1:raise ValueError('unreviewed multi-song bank')
  base=s+ptr;ppqn,nt,normal,loop=struct.unpack_from('>4H',data,base);seq=parse_stream(data,base+normal,d)
  samples={};regions={};errors=[]
  for ins in bank['instruments']:
   for r in ins['regions']:
    if not r['valid']:continue
    key=(r['sample_relative_offset'],r['pcm_bits'],r['pcm_frames'],r['loop_start_frames'],r['loop_mode']);regions[(ins['program'],r['region_offset'])]=key
    if key in samples:continue
    try:
     if not r['sample_in_bounds'] or not r['loop_geometry_valid']:raise ValueError('invalid geometry')
     if r['loop_mode']=='forward':plan=plan_loop(r['pcm_frames'],r['loop_start_frames'],r['pcm_frames'],512*1024)
     elif r['loop_mode']=='off':plan={'ratio_numerator':1,'ratio_denominator':1,'original_period_frames':r['pcm_frames'],'resampled_loop_frames':r['pcm_frames'],'adpcm_bytes':((r['pcm_frames']+27)//28+1)*16}
     else:raise ValueError('unsupported '+r['loop_mode'])
     samples[key]=plan
    except ValueError as ex:errors.append(str(ex))
  used=set();keys=set();ambiguous=0;pitchbad=0;program_channels=set();resolution_reasons=collections.Counter()
  for n in seq['notes']:
   p=n['program'];rr=[]
   if n['bank']==0 and p<len(bank['instruments']):rr=[r for r in bank['instruments'][p]['regions']if r['valid'] and r['key_low']<=n['key']<=r['key_high']]
   if len(rr)!=1:
    ambiguous+=1;resolution_reasons['nonzero_bank' if n['bank'] else 'program_out_of_range' if p>=len(bank['instruments']) else 'no_key_region' if not rr else 'overlapping_regions']+=1;continue
   r=rr[0];key=regions[(p,r['region_offset'])];used.add(key);keys.add((key,n['key']));program_channels.add((p,n['channel']))
   if key in samples:
    try:corrected_pitch(samples[key],n['key'],r['unity_key'],r['fine_tune_cents'])
    except ValueError:pitchbad+=1
  cc=collections.defaultdict(set)
  for ev in seq['events']:
   if ev['type']=='controller':cc[ev['controller']].add(ev['value'])
  unsupported_cc=sorted(k for k in cc if k not in [0,32,7,11,10,1])
  pressures=sum(x['type']=='pressure'for x in seq['events'])
  r={'record':ordinal,'title':None,'parser_status':seq['status'],'notes_first_traversal':len(seq['notes']),'programs_declared':bank['instrument_count'],'samples_declared_unique':len(samples),'samples_used':len(used),'regions':bank['region_count'],'sample_key_fits_used':len(keys),'vab_program_channel_pairs':len(program_channels),'projected_adpcm_complete':not errors,'projected_adpcm_declared_bytes':sum(p['adpcm_bytes']for p in samples.values()),'projected_adpcm_used_bytes':sum(samples[k]['adpcm_bytes']for k in used if k in samples),'peak_gate_overlap_lower_bound':polyphony(seq['notes'],bank)['peak_gate_overlap_excluding_release_sustain_and_loop_carry'],'unresolved_or_ambiguous_notes':ambiguous,'resolution_reasons':dict(resolution_reasons),'used_samples_without_supported_plan':sum(k not in samples for k in used),'out_of_spu_pitch_range_notes':pitchbad,'unsupported_controller_numbers':unsupported_cc,'nonzero_bank_controls':any(v for k in [0,32]for v in cc.get(k,[])),'pressure_events':pressures,'loop_modes':bank['loop_modes'],'geometry_errors':sorted(set(errors+list(str(x)for x in bank['warnings']))),'fixed_table_shape_differs_from_mio':(bank['instrument_count'],len(samples),len(keys))!=(12,21,125),'declared_peg_regions':bank['peg_regions'],'declared_plfo_regions':bank['plfo_regions']}
  rows.append(r)
 return {'schema':1,'source_sha256':SOURCE,'scope':'read-only first-traversal feature and projected resource census, not conversion/title mapping/game acceptance','records':rows,'summary':{'records':len(rows),'parser_validated':sum(x['parser_status'].startswith('validated')for x in rows),'ambiguous_note_records':[x['record']for x in rows if x['unresolved_or_ambiguous_notes']],'pitch_range_records':[x['record']for x in rows if x['out_of_spu_pitch_range_notes']],'unsupported_control_records':[x['record']for x in rows if x['unsupported_controller_numbers'] or x['nonzero_bank_controls'] or x['pressure_events']],'geometry_error_records':[x['record']for x in rows if x['geometry_errors']],'projected_declared_adpcm_range':[min(x['projected_adpcm_declared_bytes']for x in rows),max(x['projected_adpcm_declared_bytes']for x in rows)],'max_gate_overlap':max(x['peak_gate_overlap_lower_bound']for x in rows),'shape_differs_records':sum(x['fixed_table_shape_differs_from_mio']for x in rows)},'limits':['ADPCM sizes include current forward-loop resampling plan and natural one-shot terminal block, but no PCM encoding was performed.','No safe SPU capacity inferred: native allocator, SE/voice and reverb reservations still apply.','Gate overlap excludes releases/sustain and loop carry; it is not a complete hardware voice requirement.','Declared-bank and used-note resources differ; pruning unused regions requires further native control analysis.','Current fixed tables and identity-gated converter remain representative-only; numeric shape equality is not compatibility.']}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('bgm',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();j=audit(a.bgm.read_bytes());a.out.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n');print(json.dumps(j['summary'],indent=2))
