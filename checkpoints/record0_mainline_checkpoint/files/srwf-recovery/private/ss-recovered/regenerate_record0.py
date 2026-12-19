from pathlib import Path
import sys,json,hashlib,struct
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_convert_layers import convert
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from layer_note_stream import pack
from layer_score import decode
from spu_loop_resample import corrected_pitch
P=ROOT/'srwf-recovery/private/ss-recovered';raw=(P/'inputs/ss-f/files/BGM.BIN').read_bytes();expected=json.loads((ROOT/'srwf-code-recovery/manifests/layer-conversion-regression.json').read_text());prior=json.loads((ROOT/'srwf-code-recovery/manifests/layer-note-streams.json').read_text())['records'];reports=[]
for record,key in [(0,'technical_only')]:
 out=P/f'layer-{record}';out.mkdir(exist_ok=True);vb,ins,ev,plan=convert(raw,record)
 assert len(vb)==90784 # earlier catalog projected complete ADPCM budget; not SPU reservation
 (out/'samples.adpcm').write_bytes(vb)
 for name,obj in [('instruments',ins),('events',ev),('layer-plan',plan)]:(out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
 t,s,end,_=struct.unpack_from('>4I',raw,record*16);base=s+struct.unpack_from('>I',raw,s+2)[0];seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],end);plans=unify(plan_loop_carry(seq,inspect(raw[t:s])));pitches={}
 for item in (plans['first'],plans['loop']):
  if item is None:continue
  for n in item['notes']:
   region=item['regions'][n['region_id']];sample=ins['samples'][n['sample_id']];assert sample['source_geometry']==item['samples'][n['sample_id']]['source_geometry'];pitches[n['region_id'],n['key']]=corrected_pitch(sample['resample_plan'],n['key'],region['unity_key'],region['fine_tune_cents'])['register']
 pair=pack(plans,pitches,program_count=len(ins['instruments']),ppqn=ev['ppqn'],loop_start_tick=seq.get('loop_start_tick'),end_tick=seq['end_tick'])
 r={'record':record,'sample_bytes':len(vb),'sample_sha256':hashlib.sha256(vb).hexdigest(),'regions':len(plan['regions']),'samples':len(ins['samples']),'native_programs':len(plan['native_programs']),'layer_notes':len(ev['notes']),'identity_confirmed':record==31,'fields':{},'hashes':{}}
 old=None
 for n in ['first','steady']:
  (out/(n+'.sfsc')).write_bytes(pair[n]);(out/(n+'.groups')).write_bytes(pair[n+'_groups']);(out/(n+'-silent.json')).write_text(json.dumps(pair[n+'_silent'],indent=2)+'\n')
  vals={n+'_bytes':len(pair[n]),n+'_events':len(decode(pair[n],profile=pair['profile'])[1]),n+'_source_groups':sum(x>0 for x in pair[n+'_groups']),n+'_silent_timers':len(pair[n+'_silent'])}
  if old is not None:
   for k,v in vals.items():assert old[k]==v,(k,old[k],v)
  r['fields'].update(vals)
 (out/'shared-plans.json').write_text(json.dumps(plans,indent=2)+'\n');(out/'stream-profile.json').write_text(json.dumps(pair['profile'],indent=2)+'\n')
 for f in out.iterdir():
  if f.is_file():r['hashes'][f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
 (out/'verification.json').write_text(json.dumps(r,indent=2)+'\n');reports.append(r);print(json.dumps({k:v for k,v in r.items()if k!='hashes'}),flush=True)
(P/'record0-regenerated.json').write_text(json.dumps(reports,indent=2)+'\n')
