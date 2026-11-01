"""Specialize single-voice preparation, retaining native claim/commit guards."""
def generate(s):
    def replace(old,new,n):
        nonlocal s
        if s.count(old)!=n:raise ValueError('native voice source shape changed: '+old)
        s=s.replace(old,new)
    replace('volatile uint8_t*z;', '', 2)
    replace('z=(volatile uint8_t *)&batch;for(i=0;i<sizeof batch;i++)z[i]=0;',
            'batch.state=0;',2)
    replace('svl_prepare(b->epochs,&batch,note,&voice,1)',
            'srv_prepare_one(b->epochs,&batch,note,voice)',2)
    return '#include "voice_single.h"\n'+s
