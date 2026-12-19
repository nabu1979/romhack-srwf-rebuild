from pathlib import Path
import sys,json,struct,hashlib,math
P=Path(__file__).resolve().parent;ROOT=P.parents[2];sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_analysis_tones import inspect
from ss_control_analysis import decode_layer,driver_v220_velocity
from audit_layer_profile_coverage import reasons
from ss_envelope_plan import source_pitch_register
from ss_native_timing_fit import native_timing_plan
raw=(P/'inputs/ss-f/files/BGM.BIN').read_bytes();driver=(P/'inputs/ss-f/files/SDDRVS.TSK').read_bytes();t,s,e,_=struct.unpack_from('>4I',raw,0);tone=raw[t:s];bank=inspect(tone);out=P/'layer-0';plans=json.loads((out/'shared-plans.json').read_text());regions=plans['first']['regions'];rows=[];decoded=[];velindices=[]
for rid,r in enumerate(regions):
 assert not reasons(tone,bank,r)
 d=decode_layer(tone[r['region_offset']:r['region_offset']+32]);decoded.append(d);v=d['velocity_table_index']
 if v not in velindices:velindices.append(v)
 l=d['hardware_lfo'];waves={'sawtooth':0,'square':1,'triangle':2,'noise':3};packed=int(d['driver_flags']['hardware_lfo_modulation_wheel_gate'])|(waves[l['pitch_wave']]<<1)|(waves[l['amp_wave']]<<3)|(l['amp_depth_code']<<5)|(l['pitch_depth_code']<<8)|(l['frequency_code']<<11)
 if l['pitch_depth_code'] or l['amp_depth_code']:assert l['frequency_code']==20 and l['pitch_depth_code']==4 and l['pitch_wave']!='noise' and l['amp_wave']!='noise'
 ins=bank['instruments'][r['source_program']];rows.append([r['source_program'],r['sample_id'],r['key_low'],r['key_high'],d['total_level'],d['routing']['direct_pan'],d['routing']['direct_level'],velindices.index(v),ins['volume_bias'],packed])
keys=[];fits=[]
for rid,key in sorted({(n['region_id'],n['key'])for p in (plans['first'],plans['loop']) for n in p['notes']}):
 r=regions[rid];pitch=source_pitch_register(driver,key,r['unity_key'],round(r['fine_tune_cents']*256/100),0);times,fit=native_timing_plan(decoded[rid]['envelope'],pitch);keys.append([rid,key,fit['adsr1'],fit['adsr2']]);fits.append(dict(region=rid,key=key,source_pitch=pitch,targets=times,fit=fit))
velbase,peg=struct.unpack_from('>2H',tone,2);velocity=[]
for i in velindices:
 off=velbase+10*i;assert off+10<=peg
 velocity.append([driver_v220_velocity(v,[tone[off+k]for k in (0,3,6,9)],[tone[off+k]for k in (1,4,7)],[tone[off+k]for k in (2,5,8)])for v in range(128)])
ranges=[i['pitchbend_range']for i in bank['instruments']];bends={}
for code in ranges:
 span=24 if code==13 else code
 for v in range(128):
  word=(v-64)*4*span;q=round(4096*2**(((v-64)*span/64)/12));assert word not in bends or bends[word]==q;bends[word]=q
mapping=[[-1]*16 for r in regions]
for p in plans['first']['native_programs']:
 for rid in p['region_ids']:assert mapping[rid][p['channel']]==-1;mapping[rid][p['channel']]=p['native_program']
for phase in ('first','loop'):
 for n in plans[phase]['notes']:assert mapping[n['region_id']][n['channel']]==n['native_program']
def arr(typ,name,data):
 def fmt(v):return '{'+','.join(fmt(x)if isinstance(x,(list,tuple))else str(x)for x in v)+'}'
 return 'static const '+typ+' '+name+' = '+fmt(data)+';\n'
c='#include "srwf_layer_profile.h"\n/* Private record0 data. Existing provisional timing approximation; not audio acceptance. */\n'
c+=arr('struct slp_region',f'regions[{len(rows)}]',rows)+arr('struct slp_keyfit',f'keys[{len(keys)}]',keys)+arr('struct slp_bend',f'bends[{len(bends)}]',sorted(bends.items()))+arr('uint8_t',f'velocity[{len(velocity)}][128]',velocity)+arr('uint8_t',f'ranges[{len(ranges)}]',ranges)
c+=f'const struct slp_profile record0_profile={{regions,keys,bends,velocity,ranges,{len(rows)},{len(keys)},{len(bends)},{len(velocity)},{len(ranges)}}};\n';(out/'profile.c').write_text(c)
for name,obj in [('keyfits',fits),('native-mapping',mapping)]: (out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
report=dict(record=0,regions=len(rows),keys=len(keys),bend_words=len(bends),velocity_tables=len(velocity),source_programs=len(ranges),native_programs=len(plans['first']['native_programs']),all_used_first_and_steady_keys_fitted=True,staged_vab_generated=False,quality='Existing static native-model timing fit only; no envelope-shape/source-sound equivalence or listening acceptance',profile_sha256=hashlib.sha256(c.encode()).hexdigest());(out/'profile-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
