"""Explicit legacy/generalized catalogue batch; every stage remains separate."""
from pathlib import Path
import argparse,collections,json,sys,time,traceback
P=Path(__file__).resolve().parent;sys.path[:0]=[str(P),str(P/'velocity'),str(P/'envelope'),str(P/'effects'),str(P/'high_pitch')]
from common_pipeline import *
from velocity import driver_v220_velocity
ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('legacy','velocity','candidate'),required=True);ap.add_argument('--records');ap.add_argument('--reuse-samples',action='store_true');ap.add_argument('--special-candidates',action='store_true');ap.add_argument('--prove-unused-effects',action='store_true');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
if a.out.exists():raise ValueError('new batch output required')
a.out.mkdir(parents=True)
records=list(range(65)) if a.records is None else [int(x)for x in a.records.split(',')]
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
kwargs=dict(prune=a.mode!='legacy',eliminate_disabled_lfo=a.mode!='legacy')
if a.mode!='legacy':kwargs['velocity']=driver_v220_velocity
if a.mode=='candidate':
 from common_envelope import native_timing_plan
 kwargs.update(envelope=native_timing_plan,allow_extended_lfo=True)
if a.prove_unused_effects:
 from effects import prove_disabled_inputs
 kwargs['prove_disabled_effect_inputs']=prove_disabled_inputs
rows=[]
for record in records:
 row=dict(record=record,stages=[]);start=time.monotonic()
 def progress(stage):row['stage']=stage;row['stages'].append(stage)
 try:
  if a.reuse_samples:
   kwargs['sample_converter'],row['sample_origin']=verified_sample_cache(record)
  local=dict(kwargs)
  if a.special_candidates and record==7:
   from integrate_candidate import apply_candidate
   local.update(prune=False,post_sample_transform=apply_candidate)
  if a.special_candidates and record in (8,61):
   from special_samples import SpecialSamples
   special=SpecialSamples(raw,driver,record,pingpong_scale=8)
   local.update(sample_converter=special.convert,post_sample_transform=special.transform)
  result=build_record(raw,driver,record,a.out/f'record-{record}',progress=progress,**local)
  row.update(status='candidate_assets_generated',sample_bytes=result['sample_bytes'],regions=result['regions'])
 except Exception as exc:
  row.update(status='blocked',failure=dict(stage=row.get('stage','setup'),type=type(exc).__name__,reason=str(exc),traceback=traceback.format_exc()))
 row['seconds']=round(time.monotonic()-start,3);rows.append(row)
 report=dict(mode=a.mode,records=rows,completed_registrations=len(rows),asset_candidates=[r['record']for r in rows if r['status']=='candidate_assets_generated'],
             failures=[dict(record=r['record'],**r['failure'])for r in rows if 'failure'in r],
             limits=['Asset generation is not sound-quality acceptance or completed game replacement.','Candidate mode requires common LFO runtime and structural envelope warnings review.'])
 (a.out/'batch-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:row[k]for k in ('record','stage','status','seconds','failure')if k in row}),flush=True)
