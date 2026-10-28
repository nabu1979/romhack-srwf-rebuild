"""Reuse byte-verified accepted v007 tables in a private dynamic region profile.
No fitting, tuning, media emission or generalization to unapproved profiles.
"""
import hashlib,json,re,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def prepare(root=ROOT):
    source=(root/'private/native_trial_data/srwf_trial_data.c').read_text()
    build=json.loads((root/'private/battle_envelope_v007/resident/build.json').read_text())
    core=(root/'private/battle_envelope_v007/resident/FCORE.BIN').read_bytes()
    if hashlib.sha256(core).hexdigest()!='0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1':
        raise ValueError('accepted v007 core revision mismatch')
    def array(name,fmt,flat=False):
        match=re.search(r'\b'+name+r'\[[^=]+?= (.*);',source)
        if not match:raise ValueError('missing table '+name)
        rows=json.loads(match.group(1).replace('{','[').replace('}',']'))
        data=bytes(rows) if flat else b''.join(struct.pack(fmt,*r) for r in rows)
        at=build['symbols'][name]-0x80200000
        if at<0 or core[at:at+len(data)]!=data:raise ValueError('accepted v007 table differs: '+name)
        return rows
    regions=array('srwf_trial_regions','<4BbBH')
    keys=array('srwf_trial_keyfits','<2B3H')
    velocity=array('srwf_trial_velocity','',True)
    ranges=array('srwf_trial_bend_ranges','',True)
    ratios=array('srwf_trial_bend_q12','<128H')
    metadata=json.loads((root/'private/native_trial_data/source_tables.json').read_text())
    bysample={r['sample_id']:r for r in metadata['regions']}
    if len(regions)!=21 or len(keys)!=125 or ranges!=[2,12]:raise ValueError('Mio identity bounds')
    programs={}
    rows=[]
    for i,(tl,pan,direct,program,bias,span,lfo) in enumerate(regions):
        r=bysample[i]
        if r['program']!=program or r['velocity_table_index']!=0:raise ValueError('metadata identity')
        programs.setdefault(program,span)
        if programs[program]!=span:raise ValueError('program range disagreement')
        rows.append([program,i,r['key_low'],r['key_high'],tl,pan,direct,0,bias,lfo])
    lookup={}
    for span,ratio in zip(ranges,ratios):
        for v,q12 in enumerate(ratio):
            word=(v-64)*4*span
            if word in lookup and lookup[word]!=q12:raise ValueError('ratio conflict')
            lookup[word]=q12
    def carray(typ,name,dims,data):
        return 'static const '+typ+' '+name+dims+' = '+json.dumps(data,separators=(',',':')).replace('[','{').replace(']','}')+';\n'
    text='#include "srwf_layer_profile.h"\n/* Private accepted-Mio-derived profile; no new quality fitting. */\n'
    text+=carray('struct slp_region','regions','[21]',rows)
    text+=carray('struct slp_keyfit','keys','[125]',[[s,k,a,b]for s,k,a,b,p in keys])
    text+=carray('struct slp_bend','bends',f'[{len(lookup)}]',sorted(lookup.items()))
    text+=carray('uint8_t','velocity','[1][128]',[velocity])
    text+=carray('uint8_t','ranges','[12]',[programs[i]for i in range(12)])
    text+=f'const struct slp_profile mio_profile = {{regions,keys,bends,velocity,ranges,21,125,{len(lookup)},1,12}};\n'
    out=root/'private/mio_layer_profile';out.mkdir(exist_ok=True)
    (out/'profile.c').write_text(text)
    report=dict(scope='Mio-only accepted approximation parameter reuse; no new quality settings',
                region_count=21,key_count=125,bend_words=len(lookup),
                core_sha256=hashlib.sha256(core).hexdigest(),tables_byte_verified_against_v007=True,
                profile_c_sha256=hashlib.sha256(text.encode()).hexdigest())
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':prepare()
