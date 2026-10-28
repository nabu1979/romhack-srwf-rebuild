"""Private A/B: only source effect-enabled staging VAB tones use native EON.
Binary send approximation, not SCSP DSP reproduction. No global reverb writes.
"""
import argparse,hashlib,json,struct
from pathlib import Path

def patch(vh,ins,sem,mapping):
 if vh[:4]!=b'pBAV' or len(vh)<2592:raise ValueError('VAB')
 count=struct.unpack_from('<H',vh,18)[0]
 if count!=len(mapping) or len(vh)!=32+2048+count*512+512:raise ValueError('geometry')
 routing={(r['program'],r['region_offset']):r['routing']for r in sem['regions']}
 out=bytearray(vh);changes=[];tones=0
 for ix,p in enumerate(mapping):
  if p['vab_program']!=ix:raise ValueError('program map')
  regions=[r for r in ins['instruments'][p['source_program']]['regions']if r['valid']]
  if vh[32+16*ix]!=len(regions):raise ValueError('tone count')
  for j,r in enumerate(regions):
   at=32+2048+512*ix+32*j;t=vh[at:at+32];tones+=1
   if t[1]!=0 or list(t[6:8])!=[r['key_low'],r['key_high']] or struct.unpack_from('<2H',t,20)!=(ix,r['sample_id']+1):raise ValueError('tone identity')
   route=routing[(p['source_program'],r['region_offset'])];level=route['effect_input_mix_level']
   if level and route['effect_input_select']!=1:raise ValueError('unreviewed source effect bus')
   if level:
    out[at+1]=4;changes.append(dict(offset=at+1,vab_program=ix,tone=j,sample_id=r['sample_id'],source_imxl=level,old=0,new=4))
 if tones!=struct.unpack_from('<H',vh,20)[0]:raise ValueError('total tones')
 if [i for i,(a,b)in enumerate(zip(vh,out))if a!=b]!=[x['offset']for x in changes]:raise ValueError('unexpected mutation')
 return bytes(out),dict(changes=changes,input_sha256=hashlib.sha256(vh).hexdigest(),output_sha256=hashlib.sha256(out).hexdigest(),global_reverb_unchanged=True,source_send_levels_collapsed_to_binary=True)

def main():
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent);a.add_argument('--out',type=Path,required=True);x=a.parse_args();p=x.root/'private'
 b,r=patch((p/'vab_staging/trial.vh').read_bytes(),json.load(open(p/'converted_mio_trial/instruments.json')),json.load(open(p/'ss_control_semantics.json')),json.load(open(p/'vab_staging/report.json'))['program_map'])
 with x.out.open('xb')as f:f.write(b)
 x.out.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
