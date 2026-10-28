"""Private first-pass transport/VAB regression; does not build playable media."""
import hashlib,json
from pathlib import Path
from compact_trial_score import canonical
from layer_score import encode,decode
from layer_vab import build
ROOT=Path(__file__).resolve().parents[1]
def transport(events,plan,program_count):
 profile=dict(program_count=program_count,sample_count=len(plan['samples']),regions=[dict(program=r['source_program'],sample=r['sample_id'])for r in plan['regions']])
 rows=canonical(events)
 notes=iter(events['notes'])
 for r in rows:
  if r['type']=='note':
   n=next(notes)
   if (r['tick'],r['key'],r['program'],r['sample'])!=(n['tick'],n['key'],n['program'],n['sample_id']):raise ValueError('canonical note ordering')
   r['region']=n['region_id']
 header={k:events[k]for k in ('ppqn','loop_start_tick','end_tick')}
 data=encode(rows,profile=profile,**header)
 if decode(data,profile=profile)!=(header,rows):raise ValueError('transport roundtrip')
 return data,profile,rows

def main():
 reports=[]
 for record in (31,26):
  folder=ROOT/f'private/layer_conversion_{record}'
  events=json.loads((folder/'events.json').read_text());plan=json.loads((folder/'layer_plan.json').read_text());ins=json.loads((folder/'instruments.json').read_text());vb=(folder/'samples.adpcm').read_bytes()
  data,profile,rows=transport(events,plan,len(ins['instruments']))
  (folder/'score-v2.bin').write_bytes(data);(folder/'profile-v2.json').write_text(json.dumps(profile))
  row=dict(record=record,events=len(rows),notes=len(events['notes']),regions=len(plan['regions']),score_bytes=len(data),roundtrip_exact=True)
  if record==31:
   env=json.loads((ROOT/'private/ss_envelope_compact.json').read_text());by_sample={}
   for r in env['records']:by_sample.setdefault(r['sample_id'],r['adsr'])
   adsr={r['region_id']:by_sample[r['sample_id']]for r in plan['regions']}
   old_report=json.loads((ROOT/'private/vab_staging/report.json').read_text())
   vh,_=build(plan,ins['samples'],vb,adsr,old_report['priority'])
   assert vh==(ROOT/'private/vab_staging/trial.vh').read_bytes(),'legacy VAB changed'
   row['legacy_vab_exact']=True
  reports.append(row)
 out=dict(scope='first-pass codec and staging VAB only; no runtime/audio or loop-carry transport acceptance',records=reports)
 (ROOT/'private/layer-transport-regression.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
