"""All65 generation consistency and current C profile ABI audit, not audio QA."""
from pathlib import Path
import json,sys,subprocess,tempfile,collections
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from common_pipeline import *
batch=P/'common-candidate-batch-v3';summary=json.loads((batch/'batch-report.json').read_text())
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
old=ROOT/'srwf-recovery/private/timer-all65-drybuild';oldreport=json.loads((old/'batch-report.json').read_text());oldrows={r['record']:r for r in oldreport['records']};rows=[]
for rec in range(65):
 out=batch/f'record-{rec}';source=parse_record(raw,driver,rec);plans=json.loads((out/'shared-plans.json').read_text());samples=json.loads((out/'instruments.json').read_text())['samples'];data=(out/'samples.adpcm').read_bytes();streamprofile=json.loads((out/'stream-profile.json').read_text())
 off=0
 for s in samples:
  assert s['bank_offset']==off;block=data[off:off+s['adpcm_size']];assert sha(block)==s['sha256'];off+=len(block)
 assert off==len(data)
 for a,b in zip(phases(source['plans']),phases(plans)):
  assert a['controls_and_flow']==b['controls_and_flow'];assert a['silent_notes']==b['silent_notes'];assert len(a['notes'])==len(b['notes'])
  for first,second in zip(a['notes'],b['notes']):
   keys=set(first)|set(second)
   keys-=set(('region_id','native_program','sample_id','source_region_id','source_native_program_id'))
   assert all(first[k]==second[k]for k in keys),(rec,first,second)
   assert first['sample_id']==second['sample_id']or(rec==7 and first['region_id']==13 and first['key']==100 and second['sample_id']==21)
 expected=sum(len(x['notes'])for x in phases(source['plans']))
 actual=0
 for name in ('first','steady'):
  path=out/(name+'.sfsc')
  if not path.exists():
   assert name=='steady'and plans['loop']is None;continue
  head,events=decode(path.read_bytes(),profile=streamprofile);actual+=sum(e['type']=='note'for e in events)
 assert expected==actual
 identical=None
 if oldrows[rec].get('stages',{}).get('sample_conversion')=='pass':
  identical=data==(old/f'layer-{rec}/samples.adpcm').read_bytes();assert identical
 rows.append(dict(record=rec,sample_bytes=len(data),sample_sha256=sha(data),musical_notes_preserved=expected,unchanged_previous_sample_bank=identical,streams_complete=True,profile_generated=(out/'profile.c').exists(),staged_vab_generated=(out/'staged.vh').exists()))
compatible=[];incompatible=[]
with tempfile.TemporaryDirectory(prefix='common-abi-')as tmp:
 tmp=Path(tmp)
 for rec in summary['asset_candidates']:
  out=batch/f'record-{rec}';c=tmp/'test.c';c.write_text('#include "srwf_layer_profile.h"\n#include "'+str(out/'profile.c')+'"\nint main(void){struct slp_state s;return slp_init(&s,&record'+str(rec)+'_profile)?1:0;}\n')
  subprocess.run(['cc','-std=c99','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT/'srwf-code-recovery/driver'),str(c),str(ROOT/'srwf-code-recovery/driver/srwf_layer_profile.c'),'-o',str(tmp/'test')],check=True)
  rc=subprocess.run([str(tmp/'test')]).returncode
  (compatible if rc==0 else incompatible).append(rec)
report=dict(status='PASS',registration_count=65,rows=rows,samples_and_streams_complete=65,profiles_generated=sum(r['profile_generated']for r in rows),staged_vabs_generated=sum(r['staged_vab_generated']for r in rows),previous62_sample_banks_byte_identical=sum(r['unchanged_previous_sample_bank']is True for r in rows),musical_notes_preserved=sum(r['musical_notes_preserved']for r in rows),current_profile_C_abi_compatible=compatible,requires_generalized_LFO_backend=incompatible,
 limits=['Current C ABI acceptance is not native game/media/audio acceptance.','D1 fit structural warnings and sample candidate quality remain explicit.','Existing sample cache reused only after every hash/geometry check; special3 generated anew.'])
(P/'all65-candidate-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k!='rows'}))
