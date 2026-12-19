from pathlib import Path
import sys,json,struct,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[2];sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_control_analysis import decode_layer
from layer_vab import build
from layer_score import decode
raw=(P/'inputs/ss-f/files/BGM.BIN').read_bytes();t,s,e,_=struct.unpack_from('>4I',raw,0);tone=raw[t:s];out=P/'layer-0';plans=json.loads((out/'shared-plans.json').read_text());ins=json.loads((out/'instruments.json').read_text());fits=json.loads((out/'keyfits.json').read_text());region_adsr={}
# Explicit staging defaults use first fitted key per region; actual KeyOn must override
# selected key BEFORE ordinary Flush. This does not certify unoverridden playback.
for k in fits:region_adsr.setdefault(k['region'],(k['fit']['adsr1'],k['fit']['adsr2']))
wet=[]
for i,r in enumerate(plans['first']['regions']):
 d=decode_layer(tone[r['region_offset']:r['region_offset']+32])['routing']
 if d['effect_input_mix_level']:
  if d['effect_input_select']!=1:raise ValueError('unreviewed effect bus')
  wet.append(i)
blob,report=build(plans['first'],ins['samples'],(out/'samples.adpcm').read_bytes(),region_adsr,priority=0,reverb_regions=wet)
# Validate every first and steady event selects exactly one staged tone, matching sample.
checked=0
for phase in ('first','loop'):
 for n in plans[phase]['notes']:
  p=n['native_program'];nt=blob[32+16*p];base=32+2048+512*p;matching=[blob[base+32*j:base+32*(j+1)]for j in range(nt)if blob[base+32*j+6]<=n['key']<=blob[base+32*j+7]];assert len(matching)==1;assert struct.unpack_from('<2H',matching[0],20)==(p,n['sample_id']+1);checked+=1
(out/'staged.vh').write_bytes(blob);report.update(staged_note_matches=checked,staged_vh_sha256=hashlib.sha256(blob).hexdigest(),wet_regions=wet,priority_basis='existing apply_local_music.py invokes trial_vab --priority 0',reverb_basis='existing trial_reverb_ab.py: nonzero source send bus1 -> binary EON; no global mode write',region_adsr_basis='first used-key native timing fit per region; actual dynamic selected-key override mandatory before Flush',ready_for_audio=False)
(out/'staged-verification.json').write_text(json.dumps(report,indent=2)+'\n')
base=s+struct.unpack_from('>I',raw,s+2)[0];ppqn,nt,normal,loop=struct.unpack_from('>4H',raw,base);segments=list(struct.iter_unpack('>II',raw[base+8:base+normal]));profile=json.loads((out/'stream-profile.json').read_text());first=decode((out/'first.sfsc').read_bytes(),profile=profile)[1];steady=decode((out/'steady.sfsc').read_bytes(),profile=profile)[1]
supp=dict(record=0,title_identity_confirmed=False,source_program_count=15,samples=19,native_program_count=21,mapping_count=19,ppqn=ppqn,tempo_segments=segments,tempo_loop_index=(loop-8)//8,tempo_current_index=0,tempo_remaining_q8=segments[0][0]<<8,initial_note_q8=first[0]['tick']<<8,first_groups_count=len((out/'first.groups').read_bytes()),steady_groups_count=len((out/'steady.groups').read_bytes()),first_silent_count=0,steady_silent_count=0,all_events_per_pass_conservative_budget=max(len(first),len(steady))+1,budget_scope='whole pass + loop edge upper bound, not CPU/stack acceptance or recommended per-service budget',files={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest())for f in out.iterdir()if f.is_file()and f.suffix in ('.sfsc','.groups','.adpcm','.vh')})
(out/'asset-supplement.json').write_text(json.dumps(supp,indent=2)+'\n');print(json.dumps(report));print(json.dumps({k:v for k,v in supp.items()if k!='files'}))
