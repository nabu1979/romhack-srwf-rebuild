"""Protect not-yet-Flushed KON voices during custom BGM allocation only."""
def generate(source,active=False):
    old='(void)p;return f_native_keyon(owner,vab,program,key,velocity,pan);'
    if source.count(old)!=1:
        raise ValueError('native keyon callback shape mismatch')
    new='(void)p;return srpk_keyon((volatile uint32_t*)0x8012d4fcu,(volatile uint32_t*)0x80150a80u,f_native_keyon,owner,vab,program,key,velocity,pan);'
    source=source.replace(old,new)
    if active:
        marker='static int32_t keyon('
        if source.count(marker)!=1:raise ValueError('keyon declaration shape')
        helper='''static uint32_t srwf_active_voice_mask(void){
 unsigned v;uint32_t mask=0;
 for(v=0;v<24;v++)if(native.valid[v]&&svl_owned(native.epochs,native.notes[v])&&
    svs_owned(native.shadow,native.session,v,native.notes[v].note))mask|=1u<<v;
 return mask;
}
'''
        source=source.replace(marker,helper+marker)
        source=source.replace('return srpk_keyon(', 'return srpk_keyon_active(').replace('(volatile uint32_t*)0x80150a80u,f_native_keyon,','(volatile uint32_t*)0x80150a80u,srwf_active_voice_mask(),f_native_keyon,')
    return '#include "pending_keyon.h"\n'+source
