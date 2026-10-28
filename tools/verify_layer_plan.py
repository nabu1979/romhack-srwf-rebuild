"""Private original-input planner regressions. Never builds or distributes media."""
import hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan
from spu_loop_resample import corrected_pitch
from compact_trial_score import encode
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=ROOT/'private';b=(p/'inputs/ss-f/files/BGM.BIN').read_bytes()
 if hashlib.sha256(b).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 rows=[]
 for i in range(65):
  t,s,d,e=struct.unpack_from('>4I',b,16*i);base=s+struct.unpack_from('>I',b,s+2)[0];q=parse_stream(b,base+struct.unpack_from('>H',b,base+4)[0],d);x=plan(q,inspect(b[t:s]));row=dict(record=i,status='planned_not_converted',source_notes=len(q['notes']),expanded_notes=len(x['notes']),regions=len(x['regions']),samples=len(x['samples']),native_programs=len(x['native_programs']))
  if i==31:
   old=json.loads((p/'converted_mio_trial/events.json').read_text());ins=json.loads((p/'converted_mio_trial/instruments.json').read_text());new=[]
   for n in x['notes']:
    r=x['regions'][n['region_id']];pitch=corrected_pitch(ins['samples'][n['sample_id']]['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents']);z={k:v for k,v in n.items()if k not in ['region_id','layer_index','layer_count','lane','native_program']};z.update(spu_pitch_register=pitch['register'],pitch_quantization_error_cents=pitch['error_cents']);new.append(z)
   assert new==old['notes'] and x['controls_and_flow']==old['controls_and_flow']
   assert encode(dict(old,notes=new,controls_and_flow=x['controls_and_flow']))==encode(old)
   oldmap=json.loads((p/'vab_staging/report.json').read_text())['program_map']
   assert [(r['source_program'],r['channel'],r['native_program'])for r in x['native_programs']]==[(r['source_program'],r['channel'],r['vab_program'])for r in oldmap]
   row.update(note_control_fields_identical=True,sfsc_bytes_identical=True,native_program_map_identical=True)
  if i==26:assert len(x['notes'])==3133
  if i==61:assert len(x['notes'])==62 and len(x['samples'])==2 and len(x['regions'])==6
  rows.append(row)
 report={'scope':'Source planner only; no VAB/PCM/runtime/media build; no conversion or title identity acceptance','records':rows,'max_native_programs':max(r['native_programs']for r in rows)}
 (p/'layer_plan_regression.json').write_text(json.dumps(report,indent=2)+'\n');print('65 source plans passed; Mio note/control/SFSC/native-program identity; two-layer26/61; max native programs',report['max_native_programs'])
if __name__=='__main__':main()
