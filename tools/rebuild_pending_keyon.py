"""Protect not-yet-Flushed KON voices during custom BGM allocation only."""
def generate(source):
    old='(void)p;return f_native_keyon(owner,vab,program,key,velocity,pan);'
    if source.count(old)!=1:
        raise ValueError('native keyon callback shape mismatch')
    new='(void)p;return srpk_keyon((volatile uint32_t*)0x8012d4fcu,(volatile uint32_t*)0x80150a80u,f_native_keyon,owner,vab,program,key,velocity,pan);'
    return '#include "pending_keyon.h"\n'+source.replace(old,new)
