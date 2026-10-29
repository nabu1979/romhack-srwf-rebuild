"""Build private source-pitch/LFO sidecars, never embed original driver tables."""
from pathlib import Path
from fractions import Fraction
import json,struct,hashlib,sys
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_control_analysis import decode_layer
from ss_envelope_plan import source_pitch_register

def build(tone,driver,plans,samples,disabled):
 rows=[];waves={'sawtooth':0,'square':1,'triangle':2,'noise':3}
 for rid,r in enumerate(plans['first']['regions']):
  d=decode_layer(tone[r['region_offset']:r['region_offset']+32]);l=dict(d['hardware_lfo']);assert not l['reset_on_key_on']
  legacy_unsupported=(l['frequency_code']!=20 or l['pitch_depth_code']not in (0,4) or l['pitch_wave']=='noise' or l['amp_wave']=='noise')
  if (rid in disabled or str(rid) in disabled) and legacy_unsupported:l['pitch_depth_code']=l['amp_depth_code']=0
  word=(l['frequency_code']<<10)|(waves[l['pitch_wave']]<<8)|(l['pitch_depth_code']<<5)|(waves[l['amp_wave']]<<3)|l['amp_depth_code']
  s=samples[r['sample_id']]['resample_plan'];fixed_pitch=fixed_key=flags=0
  if s.get('kind')=='fixed_source_scsp_output':
   fixed_key=s['fixed_source_key'];fixed_pitch=s['fixed_spu_pitch_register'];flags=1
   assert r['key_low']==r['key_high']==fixed_key and not word&0xe7
   source=source_pitch_register(driver,fixed_key,r['unity_key'],round(r['fine_tune_cents']*256/100),0);assert source==s['source_pitch_register']
   step=((1024^(source&2047))<<(((source>>11)&15)^8))>>4
   ratio=Fraction(fixed_pitch*4,step)
  else:ratio=Fraction(s['ratio_numerator'],s['ratio_denominator'])
  row=(ratio.numerator,ratio.denominator,word,fixed_pitch,round(r['fine_tune_cents']*256/100),r['unity_key'],fixed_key,flags)
  rows.append(row)
 return rows,b''.join(struct.pack('<IIHHbBBB',*r)for r in rows)

def main():
 b=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files';raw=(b/'BGM.BIN').read_bytes();driver=(b/'SDDRVS.TSK').read_bytes();assert hashlib.sha256(raw).hexdigest()=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
 assert hashlib.sha256(driver).hexdigest()=='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
 g=P/'generated';g.mkdir(exist_ok=True);report=[]
 for record in range(65):
  d=P.parent/'common-candidate-batch-v3'/f'record-{record}';plans=json.loads((d/'shared-plans.json').read_text());ins=json.loads((d/'instruments.json').read_text());disabled=json.loads((d/'disabled-lfo-proofs.json').read_text())if(d/'disabled-lfo-proofs.json').exists()else{}
  a,b,_,_=struct.unpack_from('>4I',raw,record*16);rows,data=build(raw[a:b],driver,plans,ins['samples'],disabled);(g/f'record-{record}.bin').write_bytes(data)
  report.append(dict(record=record,regions=len(rows),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),profile_present=(d/'profile.c').exists(),fixed_variants=[dict(region=i,key=r[6],pitch=r[3],ratio=[r[0],r[1]])for i,r in enumerate(rows)if r[7]]))
 (P/'generation-report.json').write_text(json.dumps(dict(status='SIDECARS_ONLY_NOT_RUNTIME_READY',records=report,total_bytes=sum(r['bytes']for r in report)),indent=2)+'\n');print(dict(records=len(report),bytes=sum(r['bytes']for r in report)))
if __name__=='__main__':main()
