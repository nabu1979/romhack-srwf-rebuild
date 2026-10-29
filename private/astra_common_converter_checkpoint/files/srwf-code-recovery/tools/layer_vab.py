"""Self-authored variable-region VAB staging, not a playback or EG fitter.
Requires explicit per-region ADSR choices and lane assignments; no fallback tone.
No original bytes embedded. Legacy Mio builder is unchanged.
"""
import hashlib,struct

def build(plan,samples,adpcm,region_adsr,priority,reverb_regions=()):
 if not isinstance(priority,int)or not 0<=priority<=127:raise ValueError('priority')
 regions=plan['regions'];progs=plan['native_programs'];wet=set(reverb_regions)
 if not 0<len(progs)<=128 or not 0<len(samples)<=255:raise ValueError('program/sample capacity')
 if any(r['region_id']!=i for i,r in enumerate(regions)):raise ValueError('region IDs')
 if any(p['native_program']!=i for i,p in enumerate(progs)):raise ValueError('program IDs')
 if not wet.issubset(range(len(regions))):raise ValueError('reverb region bounds')
 # A syntactically valid VAB must still cover every resolved layer note.
 for n in plan['notes']:
  pid=n['native_program'];rid=n['region_id']
  if type(pid) is not int or not 0<=pid<len(progs) or type(rid) is not int or not 0<=rid<len(regions):raise ValueError('note program/region bounds')
  p=progs[pid];r=regions[rid]
  if rid not in p['region_ids'] or n['channel']!=p['channel'] or n['program']!=p['source_program'] or n['lane']!=p['lane']:raise ValueError('note program coverage')
  if n['sample_id']!=r['sample_id'] or n['program']!=r['source_program'] or n['lane']!=r['lane'] or not r['key_low']<=n['key']<=r['key_high']:raise ValueError('note region coverage')
 sizes=[0];end=0
 for i,s in enumerate(samples):
  n=s['adpcm_size']
  if s['sample_id']!=i or s['bank_offset']!=end or not 0<n<=65535*8 or n%16:raise ValueError('sample geometry')
  chunk=adpcm[end:end+n]
  if len(chunk)!=n or hashlib.sha256(chunk).hexdigest()!=s['sha256']:raise ValueError('sample bytes')
  sizes.append(n//8);end+=n
 if end!=len(adpcm):raise ValueError('trailing sample bytes')
 programs=bytearray(128*16);tones=bytearray(len(progs)*512);nt=0
 for i,p in enumerate(progs):
  ids=p['region_ids']
  if not 0<len(ids)<=16 or len(set(ids))!=len(ids):raise ValueError('tone capacity/duplicates')
  programs[i*16:i*16+5]=bytes([len(ids),127,priority,0,64]);used=set()
  for j,rid in enumerate(ids):
   if not 0<=rid<len(regions):raise ValueError('region bounds')
   r=regions[rid];lo,hi=r['key_low'],r['key_high'];sample=r['sample_id']
   if r['source_program']!=p['source_program']or r['lane']!=p['lane']:raise ValueError('region/program lane mismatch')
   if not 0<=lo<=hi<=127 or not 0<=sample<len(samples):raise ValueError('key/sample bounds')
   keys=set(range(lo,hi+1))
   if used&keys:raise ValueError('native key must select only one tone')
   used|=keys
   if rid not in region_adsr:raise ValueError('explicit region envelope required')
   a,b=region_adsr[rid]
   if not all(isinstance(v,int)and 0<=v<=65535 for v in (a,b)):raise ValueError('ADSR bounds')
   tone=bytearray(32);tone[:8]=bytes([priority,4 if rid in wet else 0,127,64,60,0,lo,hi]);tone[12:14]=bytes([12,12]);struct.pack_into('<4H',tone,16,a,b,i,sample+1)
   tones[(i*16+j)*32:(i*16+j+1)*32]=tone;nt+=1
 vh_size=32+len(programs)+len(tones)+512
 header=struct.pack('<4sIIIHHHHBBBBI',b'pBAV',7,0,vh_size+len(adpcm),0xeeee,len(progs),nt,len(samples),127,64,0,0,0xffffffff)
 return header+programs+tones+struct.pack('<256H',*(sizes+[0]*(256-len(sizes)))),{'status':'staging only; per-note ownership and dynamic region EG/pitch/gain overrides required','programs':len(progs),'tones':nt,'samples':len(samples),'vh_bytes':vh_size,'vb_bytes':len(adpcm),'priority':priority,'wet_region_count':len(wet)}
