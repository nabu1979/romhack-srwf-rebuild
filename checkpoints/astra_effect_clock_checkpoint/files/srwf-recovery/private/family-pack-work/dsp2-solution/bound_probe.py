import sys,json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/astra-common-converter'));from common_pipeline import *
sys.path.insert(0,str(ROOT/'srwf-recovery/private/astra-common-converter/velocity'));from velocity import driver_v220_velocity as vel
from ss_control_analysis import driver_v220_total_level
I=ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files';d=parse_record((I/'BGM.BIN').read_bytes(),(I/'SDDRVS.TSK').read_bytes(),10)
bs={}
for rid in (11,16,17):
 r=d['plans']['first']['regions'][rid];z=decode_layer(d['tone'][r['region_offset']:r['region_offset']+32]);pcm=np.frombuffer(d['tone'][r['sample_relative_offset']:r['sample_relative_offset']+r['pcm_bytes']],dtype=np.int8).astype(int)*256
 for velocity in [48,64,86,104,111,127]:
  v=vel(velocity,*velocity_table(d['tone'],z['velocity_table_index']));tl=driver_v220_total_level(v,z['total_level'],0,54 if rid==11 else 44)['scsp_total_level'];at=tl*4;lo=(int(pcm.min())*((at&63)^127))>>((at>>6)+7);hi=(int(pcm.max())*((at&63)^127))>>((at>>6)+7);s=16>>(7-z['routing']['effect_input_mix_level']);bs[rid,velocity]=max(-lo,hi)*s
print(bs)
notes=[];period=88320;step=387096/480/1e6
for phase,offset in [('first',0)]+[('loop',period*k)for k in range(1,5)]:
 for n in d['plans'][phase]['notes']:
  if n['region_id']in(11,16,17):notes.append(dict(n,t=(n['tick']+offset)*step,e=(n['tick']+offset+n['duration'])*step,cycle=offset//period))
for ext in [0,.033333,.066666,.1,.2]:
 ev=[]
 for i,n in enumerate(notes):
  rid=n['region_id'];b=bs[rid,n['velocity']];rel=16370/44100 if rid==11 else 130946/44100;ev.extend(((n['t']-ext,1,b,i),(n['e']+rel+ext,-1,b,i)))
 active={};mx=(0,None)
 for t,on,b,i in sorted(ev):
  if on==1:active[i]=b
  else:del active[i]
  v=sum(active.values())
  if v>mx[0]:mx=(v,(t,[(notes[j]['region_id'],notes[j]['tick'],notes[j]['velocity'],bs[notes[j]['region_id'],notes[j]['velocity']])for j in active]))
 print(ext,mx)
