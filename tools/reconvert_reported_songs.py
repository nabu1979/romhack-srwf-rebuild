from pathlib import Path
import sys,json,hashlib,time,traceback
import argparse
p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
root=args.workspace.resolve()
if args.out.exists():raise ValueError('fresh private output required')
args.out.mkdir(parents=True)
a=root/'srwf-recovery/private/astra-common-converter'
sys.path[:0]=[str(a),*[str(a/p) for p in ['velocity','envelope','effects','high_pitch']]]
from common_pipeline import build_record,convert_bank
from velocity import driver_v220_velocity
from common_envelope import native_timing_plan
from effects import prove_disabled_inputs
inp=root/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
raw=(inp/'BGM.BIN').read_bytes();driver=(inp/'SDDRVS.TSK').read_bytes()
out=args.out;cache=args.cache
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for no,record in [(10,5),(20,16),(37,36)]:
 row={'sound_test':no,'record':record,'post_sample_transform':None,'sample_cache_used':False}
 try:
  d=out/f'record-{record}'
  report=build_record(raw,driver,record,d,prune=True,velocity=driver_v220_velocity,envelope=native_timing_plan,allow_extended_lfo=True,eliminate_disabled_lfo=True,prove_disabled_effect_inputs=prove_disabled_inputs,sample_converter=convert_bank,progress=lambda s:print(no,s,flush=True))
  row['status']='converted';row['comparison']={p.name:{'fresh_sha256':sha(p),'current_sha256':sha(cache/f'record-{record}'/p.name),'equal':sha(p)==sha(cache/f'record-{record}'/p.name)} for p in d.iterdir() if p.is_file() and (cache/f'record-{record}'/p.name).is_file()}
 except Exception as e:row.update(status='blocked',error=str(e),traceback=traceback.format_exc())
 rows.append(row);(out/'report.json').write_text(json.dumps(rows,indent=2)+'\n');print(row['status'],flush=True)
