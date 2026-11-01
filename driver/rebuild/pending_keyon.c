#include "pending_keyon.h"
int32_t srpk_keyon(volatile uint32_t *reserved,volatile uint32_t *pending,
                  srpk_native_fn call,uint16_t owner,uint16_t vab,uint16_t program,
                  uint16_t key,uint16_t velocity,uint16_t pan){
 uint32_t saved=*reserved;
 int32_t result;
 *reserved=saved|(*pending&0x00ffffffu);
 result=call(owner,vab,program,key,velocity,pan);
 *reserved=saved;
 return result;
}
