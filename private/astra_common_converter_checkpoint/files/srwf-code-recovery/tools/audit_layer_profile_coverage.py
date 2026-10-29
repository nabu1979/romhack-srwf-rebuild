"""Measure which catalogue regions fit the existing bounded profile assumptions.
Metadata only. This is necessary-feature coverage, not a completed profile/audio
conversion, proof of capacity or approval of quality for additional songs.
"""
import collections,hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from ss_control_analysis import decode_layer,driver_v220_velocity
ROOT=Path(__file__).resolve().parents[1]
def reasons(tone,bank,r):
 d=decode_layer(tone[r['region_offset']:r['region_offset']+32]);env=d['envelope'];lfo=d['hardware_lfo'];ins=bank['instruments'][r['source_program']];bad=[]
 if env['decay1']or env['decay_level']or env['hold']or env['loop_start_link']:bad.append('envelope_topology_not_in_existing_timing_fit')
 if lfo['pitch_depth_code']or lfo['amp_depth_code']:
  if lfo['frequency_code']!=20 or lfo['pitch_depth_code']not in (0,4)or lfo['pitch_wave']=='noise'or lfo['amp_wave']=='noise':bad.append('lfo_not_in_existing_approximation')
 if d['driver_flags']['software_peg_enabled']:bad.append('software_PEG')
 if d['driver_flags']['software_plfo_enabled']:bad.append('software_PLFO')
 if ins['portamento']:bad.append('nonzero_portamento')
 if ins['pitchbend_range']>13:bad.append('bend_range')
 if not 0<=255-d['total_level']+ins['volume_bias']<=255:bad.append('invalid_source_total_level')
 vel,peg=struct.unpack_from('>2H',tone,2);i=d['velocity_table_index'];off=vel+10*i
 if off+10>peg:bad.append('velocity_table_bounds')
 else:
  try:driver_v220_velocity(1,[tone[off+k]for k in (0,3,6,9)],[tone[off+k]for k in (1,4,7)],[tone[off+k]for k in (2,5,8)])
  except ValueError:bad.append('velocity_curve_not_in_existing_decoder')
 return bad

def main():
 raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes();sha=hashlib.sha256(raw).hexdigest()
 if sha!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 rows=[];counts=collections.Counter()
 for rec in range(65):
  t,s,e,_=struct.unpack_from('>4I',raw,rec*16);tone=raw[t:s];bank=inspect(tone);base=s+struct.unpack_from('>I',raw,s+2)[0];normal=struct.unpack_from('>H',raw,base+4)[0]
  plans=unify(plan_loop_carry(parse_stream(raw,base+normal,e),bank));used=set(n['region_id']for p in (plans['first'],plans['loop']) if p is not None for n in p['notes']);features=[]
  for i in sorted(used):
   bad=reasons(tone,bank,plans['first']['regions'][i]);counts.update(bad)
   if bad:features.append(dict(region=i,reasons=bad))
  rows.append(dict(record=rec,used_regions=len(used),blocked_regions=features,existing_feature_subset=not features))
 report=dict(source_sha256=sha,scope='first+steady audible-region metadata coverage only; no source/target sound equivalence',existing_feature_subset_records=[x['record']for x in rows if x['existing_feature_subset']],region_reason_counts=dict(counts),records=rows,limits=['Passing means only no listed unsupported feature. Per-key fitting, source pitch, sample conversion, scheduler cadence, source effects, resources and actual audio still need validation.','No fallback or approximation was added, and no additional title quality was accepted.','Loop/pitch blockers are evaluated separately and can block a feature-subset record.'])
 (ROOT/'manifests/layer-profile-coverage.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ('existing_feature_subset_records','region_reason_counts')},indent=2))
if __name__=='__main__':main()
