"""Private explicit checked-DSP2 asset staging; not default admission or media."""
if not __debug__:raise RuntimeError('Checked staging requires assertions in upstream candidate verifier; optimized Python refused')
from pathlib import Path
import argparse,hashlib,json,struct,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[4]
A=ROOT/'srwf-recovery/private/astra-common-converter';F=ROOT/'srwf-recovery/private/reconstruction-v5';C=HERE.parent/'certificate'
sys.path[:0]=[str(A),str(A/'effects'),str(F),str(C)]
from common_pipeline import parse_record,decode_layer,phases,build_vab
from effect_routing import inspect_exb,classify
from prepare_canonical_candidate import verify_candidate
from checked_dsp2 import certify,emit_c,_profile_rows,POLICY,default_contract
CAN='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--record',type=int,required=True);ap.add_argument('--policy',required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 need(args.policy==POLICY,'explicit checked effect policy required');out=args.out.resolve();need(HERE in out.parents and not out.exists(),'fresh private stage required')
 candidate=F/'canonical-candidate-v3';verify_candidate(candidate,CAN)
 inputs=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files';raw=(inputs/'BGM.BIN').read_bytes();driver=(inputs/'SDDRVS.TSK').read_bytes();src=parse_record(raw,driver,args.record)
 cache=candidate/'cache'/f'record-{args.record}';plans=json.loads((cache/'shared-plans.json').read_text());samples=json.loads((cache/'instruments.json').read_text())['samples'];fits=json.loads((cache/'keyfits.json').read_text());adpcm=(cache/'samples.adpcm').read_bytes()
 names=('first.sfsc','steady.sfsc','first.groups','steady.groups','profile.c');artifacts={name:(cache/name).read_bytes() for name in names}
 kw=dict(policy=args.policy,contract=default_contract(),plans=plans,profile_rows=_profile_rows(src,plans),artifacts=artifacts)
 certificate=certify(raw,driver,args.record,**kw);fx=emit_c(certificate,raw,driver,args.record,symbol='record_effect',**kw)
 entries=certificate['entries'];need(len(entries)==len(plans['first']['regions']),'region count mismatch');dsp=inspect_exb(src['effects']);adsr={}
 for k in fits:adsr.setdefault(k['region'],(k['fit']['adsr1'],k['fit']['adsr2']))
 routes=[];wet=[]
 for i,r in enumerate(plans['first']['regions']):
  off=r['region_offset'];d=decode_layer(src['tone'][off:off+32])['routing'];x=classify(dsp,d['effect_input_select'],d['effect_input_mix_level']);e=entries[i]
  if e['active']:
   need(d['effect_input_select']==2 and d['effect_input_mix_level'] and x['proposed_eon'] is None,'sidecar/source routing mismatch')
   x.update(proposed_eon=False,status='checked_matrix_wet_not_native_eon')
  else:need(x['proposed_eon'] is not None,'live input lacks checked sidecar')
  if x['proposed_eon']:wet.append(i)
  x.update(region=i,source_region_id=r.get('source_region_id',i));routes.append(x)
 vh,report=build_vab(plans['first'],samples,adpcm,adsr,priority=0,reverb_regions=wet)
 # Read back every compiled native tone mode by program/lane mapping.
 # DSP2 rows must be non-EON; existing live bus1 rows must be EON.
 mode_checks=0
 for pid,prog in enumerate(plans['first']['native_programs']):
  for lane,rid in enumerate(prog['region_ids']):
   mode=vh[32+2048+512*pid+32*lane+1]
   need(mode==(4 if routes[rid]['proposed_eon'] else 0),'VAB EON mode readback mismatch')
   mode_checks+=1
 count=0
 for p in phases(plans):
  for n in p['notes']:
   prog=n['native_program'];nt=vh[32+16*prog];base=32+2048+512*prog
   found=[vh[base+32*j:base+32*(j+1)] for j in range(nt) if vh[base+32*j+6]<=n['key']<=vh[base+32*j+7]]
   need(len(found)==1 and struct.unpack_from('<2H',found[0],20)==(prog,n['sample_id']+1),'VAB coverage')
   count+=1
 verify_candidate(candidate,CAN)
 out.mkdir();(out/'staged.vh').write_bytes(vh);(out/'effect-sidecar.c').write_text(fx);(out/'certificate.json').write_text(json.dumps(certificate,indent=2)+'\n')
 result=dict(status='PRIVATE_CHECKED_EFFECT_ASSET_ONLY_NOT_AUDIO_OR_GAME_ACCEPTANCE',policy=args.policy,certificate_sha256=certificate['certificate_sha256'],canonical_identity=CAN,record=args.record,staged_vh_sha256=sha(vh),sidecar_sha256=sha(fx.encode()),sample_sha256=sha(adpcm),sample_bytes=len(adpcm),note_matches=count,mode_readback_checks=mode_checks,routes=routes,unchanged_cache=True,limitations=['EON off on checked DSP2 because return is represented in matrix, not because DSP is dry','No resident association/media or source timing proof','Default canonical51/14 remains unchanged'])
 (out/'stage-report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ('status','record','sample_bytes','note_matches','staged_vh_sha256','certificate_sha256')},indent=2))
if __name__=='__main__':main()
