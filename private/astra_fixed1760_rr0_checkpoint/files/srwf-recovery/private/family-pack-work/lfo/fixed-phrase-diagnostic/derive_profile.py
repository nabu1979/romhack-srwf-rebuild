"""Pure profile/descriptor transformations; no files, linking or media I/O.

Inputs are byte-exact baseline build-01 artifacts. New regions preserve original
freq/wave/reset with both LFO depths zero, so oscillator history still advances;
SLM's existing fixed-source guard enforces key78, zero bend and pitch2048.
"""
from pathlib import Path
import hashlib, re, struct
import route_plan as route

BASE=route.ROOT/'srwf-recovery/private/family-pack-work/build-01'
META=route.ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/evidence/descriptors/metadata-14.bin'
PINS={'assets.c':'0869c614049b16379a7616614a1ccbe2b4ec93d41fc5a0a75bfc5f53db10fcca',
      'profile-14.c':'25834627c43b7b0a2ddf144cd46395d519e4523d890d5aed23ff954fe1349c16',
      'streams.S':'7657b9d63804957af8713205acbf22f5cbe0f0d73405f7c8ad2d183160e9ba4c',
      'metadata-14.bin':'cbe8d405fd3423ba6a67856aa53f694a9f8d8d3aeef3401f0221f418f82fc656'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def unique_replace(text,old,new):
 if text.count(old)!=1:raise ValueError('expected unique baseline field: '+old[:55])
 return text.replace(old,new,1)

def load_base():
 out={n:(BASE/n).read_bytes() for n in ('assets.c','profile-14.c','streams.S')};out['metadata-14.bin']=META.read_bytes()
 for n,b in out.items():
  if sha(b)!=PINS[n]:raise ValueError('base identity: '+n)
 return out

def derive_profile(data,plan):
 if sha(data)!=PINS['profile-14.c']:raise ValueError('profile identity')
 s=data.decode();routes=plan['routes']
 # Exact baseline literals and fail-closed insertion; region properties mirror
 # tested actual profile/keyfit while changes are explicitly narrow.
 orig='{11,13,0,127,0,0,7,0,0,65282}'
 if s.count(orig)!=1 or len(routes)!=3:raise ValueError('region13 identity')
 extra=','.join('{11,%d,78,78,0,0,7,0,0,%d}'%(r['derived_sample'],65282&~(7<<8)) for r in routes)
 s=unique_replace(s,'regions[17]','regions[20]');s=unique_replace(s,'{14,16,0,127,0,0,7,0,0,0}};', '{14,16,0,127,0,0,7,0,0,0},'+extra+'};')
 # Must be sorted by (region,key); append after the final existing region16 key.
 s=unique_replace(s,'keys[136]','keys[139]')
 s=unique_replace(s,'{16,60,3327,24548}};', '{16,60,3327,24548},'+','.join('{%d,78,3327,24556}'%r['derived_region'] for r in routes)+'};')
 s=unique_replace(s,'{regions,keys,bends,velocity,ranges,17,136,235,1,15}',
                    '{regions,keys,bends,velocity,ranges,20,139,235,1,15}')
 return s.encode()

def derive_metadata(data,plan):
 if sha(data)!=PINS['metadata-14.bin'] or len(data)!=17*16:raise ValueError('metadata identity')
 if struct.unpack_from('<IIHHbBBB',data,13*16)!=(840,839,0x7de0,0,0,84,0,0):raise ValueError('source metadata')
 if plan['native_pitch']!=2048:raise ValueError('pitch contract')
 # This ratio is a fixed-output representation mapping, not the source sample's
 # 840/839 resampler ratio. The existing fixed-key/zero-bend guard stays intact.
 one=struct.pack('<IIHHbBBB',128,181,0x7d00,2048,0,84,78,1)
 return data+one*len(plan['routes'])

def derive_assets(data,plan,candidate_id):
 if sha(data)!=PINS['assets.c']:raise ValueError('assets identity')
 if not isinstance(candidate_id,bytes) or len(candidate_id)!=32:raise ValueError('new candidate identity required')
 s=data.decode()
 anchor='{12,14},{13,15},{14,16}};'
 s=unique_replace(s,anchor,'{12,14},{13,15},{14,16},'+','.join('{11,%d}'%r['derived_sample'] for r in plan['routes'])+'};')
 original='{14,16,0,127,{-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,16,-1}}};'
 extras=[]
 for r in plan['routes']:
  channels=[-1]*16;channels[r['channel']]=r['derived_native_program']
  extras.append('{11,%d,78,78,{%s}}'%(r['derived_sample'],','.join(map(str,channels))))
 s=unique_replace(s,original,original[:-2]+','+','.join(extras)+'};')
 s=unique_replace(s,'r14_source_lfo[17]','r14_source_lfo[20]')
 s=unique_replace(s,'{14,SR_LAYER_V2,15,17,r14_first,32237,&record14_profile,r14_regions,17}',
                    '{14,SR_LAYER_V2,15,20,r14_first,32237,&record14_profile,r14_regions,20}')
 s=unique_replace(s,'&r14_tempo,r14_mapping,17,0','&r14_tempo,r14_mapping,20,0')
 # Never misrepresent a changed descriptor set as the canonical family ID.
 line=next((x for x in s.splitlines() if 'uint8_t catalog_build_id[32]=' in x),None)
 if not line:raise ValueError('missing original catalog identity')
 original=re.fullmatch(r'.*catalog_build_id\[32\]=\{([0-9,]+)\};',line)
 if not original:raise ValueError('invalid original catalog identity')
 original_bytes=bytes(int(v) for v in original.group(1).split(','))
 if len(original_bytes)!=32 or candidate_id==original_bytes:raise ValueError('changed candidate cannot reuse original catalog identity')
 new='const __attribute__((section("srconst"))) uint8_t catalog_build_id[32]={'+','.join(map(str,candidate_id))+'};'
 s=unique_replace(s,line,new)
 return s.encode()

def rewrite_stream_assembly(data,first_path,steady_path,metadata_path):
 if sha(data)!=PINS['streams.S']:raise ValueError('streams assembly identity')
 s=data.decode()
 for label,path in (('r14_first',first_path),('r14_steady',steady_path),('r14_source_lfo',metadata_path)):
  pattern=r'('+re.escape(label)+r':\n\.incbin ")[^"\n]+("\n)'
  s,count=re.subn(pattern,lambda m:m.group(1)+str(path)+m.group(2),s)
  if count!=1:raise ValueError('assembly source label')
 return s.encode()
