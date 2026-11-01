#include "pending_keyon.h"
struct srpk_diagnostics srpk_status;
int32_t srpk_keyon(volatile uint32_t *reserved,volatile uint32_t *pending,
                  srpk_native_fn call,uint16_t owner,uint16_t vab,uint16_t program,
                  uint16_t key,uint16_t velocity,uint16_t pan){
 return srpk_keyon_active(reserved,pending,0,call,owner,vab,program,key,velocity,pan);
}
int32_t srpk_keyon_active(volatile uint32_t *reserved,volatile uint32_t *pending,
                        uint32_t active,srpk_native_fn call,uint16_t owner,uint16_t vab,
                        uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 uint32_t saved=*reserved,before=*pending;
 int32_t result;
 ++srpk_status.calls;
 *reserved=saved|((before|active)&0x00ffffffu);
 result=call(owner,vab,program,key,velocity,pan);
 /* Staged custom VAB calls contain one normal tone. A failed first pass may
  * retry only if no KON was posted; at most one fallback, never a wait loop.
  * First prefer release/idle voices. At actual active capacity, retain the
  * original native priority/ENV policy while still protecting pending KON. */
 if(result==-1&&*pending==before&&(active&~(saved|before)&0x00ffffffu)){
  ++srpk_status.fallbacks;
  *reserved=saved|(before&0x00ffffffu);
  result=call(owner,vab,program,key,velocity,pan);
  if(result>0)++srpk_status.recovered;
 }
 if(result<=0)++srpk_status.failures;
 *reserved=saved;
 return result;
}
