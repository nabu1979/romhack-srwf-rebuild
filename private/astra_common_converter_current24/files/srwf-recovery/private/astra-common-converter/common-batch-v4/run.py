#!/usr/bin/env python3
"""New opt-in candidate batch. Frozen common v3 implementation is reused.
Record9 requires a separate certificate-bound gate/profile bundle, not an
infinite-release fallback. Asset compilation is not runtime/audio acceptance.
"""
from pathlib import Path
import argparse,json,sys,time,traceback
P=Path(__file__).resolve().parent;A=P.parent;sys.path[:0]=[str(A),str(A/'velocity'),str(A/'envelope'),str(A/'effects'),str(A/'high_pitch')]
from common_pipeline import build_record,verified_sample_cache,ROOT
from velocity import driver_v220_velocity
from common_envelope import native_timing_plan
from effects import prove_disabled_inputs

def run(out,records):
 if out.exists():raise ValueError('new output directory required')
 out.mkdir(parents=True)
 inp=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files';raw=(inp/'BGM.BIN').read_bytes();driver=(inp/'SDDRVS.TSK').read_bytes();rows=[]
 for record in records:
  row=dict(record=record,stages=[]);start=time.monotonic()
  def progress(stage):row['stage']=stage;row['stages'].append(stage)
  try:
   if record==9:
    # Import is explicit only after the certificate-bound builder exists.
    from record9 import build
    result=build(raw,driver,out/f'record-{record}',progress=progress)
   else:
    converter,origin=verified_sample_cache(record);row['sample_origin']=origin
    kw=dict(prune=True,velocity=driver_v220_velocity,envelope=native_timing_plan,allow_extended_lfo=True,eliminate_disabled_lfo=True,prove_disabled_effect_inputs=prove_disabled_inputs,sample_converter=converter)
    if record==7:
     from integrate_candidate import apply_candidate
     kw.update(prune=False,post_sample_transform=apply_candidate)
    if record in (8,61):
     from special_samples import SpecialSamples
     s=SpecialSamples(raw,driver,record,pingpong_scale=8);kw.update(sample_converter=s.convert,post_sample_transform=s.transform)
    result=build_record(raw,driver,record,out/f'record-{record}',progress=progress,**kw)
   row.update(status='candidate_assets_generated',sample_bytes=result['sample_bytes'],regions=result['regions'])
  except Exception as e:row.update(status='blocked',failure=dict(stage=row.get('stage','setup'),type=type(e).__name__,reason=str(e),traceback=traceback.format_exc()))
  row['seconds']=round(time.monotonic()-start,3);rows.append(row)
  report=dict(mode='conditional-candidate-v4',records=rows,completed_registrations=len(rows),asset_candidates=[r['record']for r in rows if r['status']=='candidate_assets_generated'],failures=[dict(record=r['record'],**r['failure'])for r in rows if'failure'in r],limits=['Not an adopted runtime/media or audio-quality policy.','Record9 requires the explicit unmeasured target-time contract and forced-stop release policy in its certificate.','Active DSP buses2/4 remain unsupported; bus1 retains the prior EON approximation.','Original native voice contention, LFO refresh timing and source/target audible equivalence are separate gates.'])
  (out/'batch-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:row[k]for k in ('record','stage','status','seconds','failure')if k in row}),flush=True)
 return report
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--records');args=ap.parse_args();run(args.out,list(range(65))if args.records is None else [int(n)for n in args.records.split(',')])
