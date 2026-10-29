"""Explicit diagnostic bus4 collapse; never a canonical effect admission.
No tone/source rewrite, global reverb changes, voice duplication, or new IRQ.
The native binary EON approximation cannot preserve independent DSP paths/send gains.
"""
from pathlib import Path
import argparse, hashlib, json, struct, sys
P=Path(__file__).resolve().parent;PRIVATE=P.parent;A=PRIVATE/'astra-common-converter';F=PRIVATE/'reconstruction-v5'
sys.path[:0]=[str(A),str(A/'effects'),str(P.parents[2]/'srwf-code-recovery/tools')]
from effect_routing import inspect_exb,classify
from effects import prove_disabled_inputs
from common_pipeline import build_vab,decode_layer,phases,parse_record
POLICIES=('live_bus4_binary_native_eon_diagnostic_v1','live_bus4_dry_control_diagnostic_v1')
CANDIDATE_SHA='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
sha=lambda b:hashlib.sha256(b).hexdigest()
def select_route(dsp,bus,level,policy):
 if policy not in POLICIES:raise ValueError('Explicit known diagnostic policy required')
 if type(bus)is not int or type(level)is not int:raise ValueError('Integer bus and level required')
 result=classify(dsp,bus,level)
 if result['proposed_eon'] is None:
  if bus!=4:raise ValueError('Unreviewed live source bus remains refused: '+str(bus))
  result.update(proposed_eon=policy==POLICIES[0],status=policy,
   lost_semantics=['Independent source MIXS4 transfer function and stereo returns','Per-voice source IMXL send gain','Source DSP timing/feedback/filter state'])
 return result

def stage(plans,samples,adpcm,fits,tone,exb,policy):
 if policy not in POLICIES:raise ValueError('Explicit diagnostic policy required')
 dsp=inspect_exb(exb);adsr={};routes=[];wet=[]
 for f in fits:adsr.setdefault(f['region'],(f['fit']['adsr1'],f['fit']['adsr2']))
 for i,r in enumerate(plans['first']['regions']):
  off=r['region_offset'];d=decode_layer(tone[off:off+32])['routing']
  x=select_route(dsp,d['effect_input_select'],d['effect_input_mix_level'],policy)
  x.update(region=i,source_region_id=r.get('source_region_id',i),source_program=r['source_program'],source_region_offset=off);routes.append(x)
  if x['proposed_eon']:wet.append(i)
 vh,report=build_vab(plans['first'],samples,adpcm,adsr,priority=0,reverb_regions=wet)
 checked=0;mode_offsets={}
 for pid,p in enumerate(plans['first']['native_programs']):
  for j,rid in enumerate(p['region_ids']):mode_offsets[32+2048+512*pid+32*j+1]=rid
 for phase in phases(plans):
  for n in phase['notes']:
   p=n['native_program'];nt=vh[32+16*p];base=32+2048+512*p
   matching=[vh[base+32*j:base+32*(j+1)]for j in range(nt)if vh[base+32*j+6]<=n['key']<=vh[base+32*j+7]]
   if len(matching)!=1 or struct.unpack_from('<2H',matching[0],20)!=(p,n['sample_id']+1):raise ValueError('Layer note coverage differs')
   checked+=1
 report.update(status='DIAGNOSTIC_ONLY_NOT_CANONICAL_OR_AUDIO_ACCEPTED',policy=policy,vh_sha256=sha(vh),vb_sha256=sha(adpcm),source_tone_sha256=sha(tone),source_exb_sha256=sha(exb),routes=routes,mode_byte_region={str(k):v for k,v in mode_offsets.items()},staged_note_matches=checked,
  canonical_admission_changed=False,source_or_pcm_rewritten=False,native_global_reverb_changed=False,tempo_score_profile_eg_pitch_gain_changed=False,
  limits=['Not recovery of lost accepted-v5 record32 effect policy','Binary EON maps live bus4 onto existing shared native global effect, or removes only bus4 send for dry control','Existing bus1 binary approximation and proven-unread dry routes retained','No SCSP DSP equivalence, all65 quality, or SE coexistence claim','Bus2 and other live non-bus1/4 inputs still refused'])
 return vh,report

def main():
 if not __debug__:raise RuntimeError('Assertions required')
 sys.path.insert(0,str(F));from prepare_canonical_candidate import verify_candidate
 candidate=F/'canonical-candidate-v3';verify_candidate(candidate,CANDIDATE_SHA)
 root=PRIVATE/'ss-recovered/inputs/ss-f/files';raw=(root/'BGM.BIN').read_bytes();driver=(root/'SDDRVS.TSK').read_bytes()
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=P/'generated');out=ap.parse_args().out.resolve()
 if P not in out.parents:raise ValueError('Diagnostic output must stay under this private stage')
 out.mkdir(exist_ok=False);rows=[]
 for record in range(65):
  src=parse_record(raw,driver,record);cache=candidate/'cache'/f'record-{record}'
  inputs={name:sha((cache/name).read_bytes())for name in ('shared-plans.json','instruments.json','keyfits.json','samples.adpcm','profile.c','first.sfsc')}
  plans=json.loads((cache/'shared-plans.json').read_text());samples=json.loads((cache/'instruments.json').read_text())['samples'];fits=json.loads((cache/'keyfits.json').read_text());adpcm=(cache/'samples.adpcm').read_bytes()
  row={'record':record,'input_sha256':inputs};blobs=[];reports=[]
  for policy in POLICIES:
   try:blob,report=stage(plans,samples,adpcm,fits,src['tone'],src['effects'],policy)
   except ValueError as e:
    assert record==10 and str(e)=='Unreviewed live source bus remains refused: 2',(record,str(e));row['status']='BUS2_REMAINS_REFUSED';row['reason']=str(e);break
   blobs.append(blob);reports.append(report)
  if blobs:
   assert len(blobs)==2
   canonical=cache/'staged.vh'
   if canonical.exists():
    assert blobs[0]==blobs[1]==canonical.read_bytes();row.update(status='CANONICAL_VH_BYTE_IDENTICAL_BOTH_DIAGNOSTIC_POLICIES',vh_sha256=sha(blobs[0]))
   else:
    offsets=[i for i,(x,y)in enumerate(zip(*blobs))if x!=y]
    assert offsets and len(blobs[0])==len(blobs[1])
    for i in offsets:
     assert blobs[0][i]==4 and blobs[1][i]==0 and str(i)in reports[0]['mode_byte_region']
     rid=reports[0]['mode_byte_region'][str(i)];assert reports[0]['routes'][rid]['source_bus']==4
    folder=out/f'record-{record}';folder.mkdir()
    for blob,report,name in zip(blobs,reports,('bus4-eon','bus4-dry-control')):
     (folder/(name+'.vh')).write_bytes(blob);(folder/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    row.update(status='EXPLICIT_DIAGNOSTIC_PAIR_NOT_ADOPTED',changed_mode_offsets=offsets,vh_sha256=[sha(b)for b in blobs],source_exb_sha256=sha(src['effects']))
  rows.append(row)
 assert len([r for r in rows if r['status'].startswith('CANONICAL')])==51
 assert [r['record']for r in rows if r['status'].startswith('EXPLICIT')]==[18,23,32,35,40,41,45,46,49,52,53,54,62]
 verify_candidate(candidate,CANDIDATE_SHA)
 report={'status':'PASS_ISOLATED_DIAGNOSTIC_BUILD_AND_PRESERVATION','canonical_candidate_identity':CANDIDATE_SHA,'canonical_admission_unchanged':{'accepted_vab':51,'refused_vab':14},'diagnostic_only_pairs':13,'remaining_bus2_refusal':[10],'policies':POLICIES,'records':rows,'external_writes':False}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='records'},indent=2))
if __name__=='__main__':main()
