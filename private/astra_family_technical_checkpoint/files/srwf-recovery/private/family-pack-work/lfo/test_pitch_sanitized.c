#include "fast_pitch.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
extern uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4];
extern uint16_t spu[192];
extern struct fpp_gate gate;
extern uint32_t serial;
int setup(unsigned);int publish(void);int apply(unsigned);int old_apply(unsigned);
int stop_capture(void);int publish_tail(void);void steal(void);void disable(void);
void poison_serial(void);int apply_invalid_mmio(unsigned);
struct image {uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4];uint16_t spu[192];};
static void take(struct image*x){memcpy(x->records,records,1296);memcpy(x->shadow,shadow,384);memcpy(x->dirty,dirty,24);memcpy(x->kon,kon,4);memcpy(x->kof,kof,4);memcpy(x->spu,spu,384);}
static void w(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
static void unchanged(const struct image*a){struct image b;take(&b);assert(!memcmp(a,&b,sizeof b));}
int main(void){unsigned v,m,tail,cases=0;struct image before,expected,after;
 for(tail=0;tail<2;tail++)for(v=0;v<24;v++)for(m=0;m<256;m++){
  assert(!setup(v));dirty[v]=(uint8_t)m;assert(!publish());
  if(tail){assert(!stop_capture());assert(!publish_tail());take(&before);assert(old_apply(1111)==1);unchanged(&before);}
  take(&before);
  if(m&~0x3d){assert(apply(0x1234)==-1);unchanged(&before);}
  else{
   expected=before;w(expected.shadow+16*v+4,0x1234);expected.spu[8*v+2]=0x1234;
   if(!tail)w(expected.records+54*v+4,0x1234);
   expected.dirty[v]&=(uint8_t)~4u;
   assert(!apply(0x1234));take(&after);assert(!memcmp(&expected,&after,sizeof after));
  }
  cases++;
 }
 for(v=0;v<24;v++){
  assert(!setup(v)&&!publish());steal();take(&before);
  assert(apply_invalid_mmio(1111)==1);unchanged(&before);
  assert(!setup(v)&&!publish());disable();take(&before);
  assert(apply_invalid_mmio(1111)==1);unchanged(&before);
  assert(!setup(v)&&!publish());poison_serial();disable();take(&before);
  assert(gate.poisoned&&publish()==-1&&apply_invalid_mmio(1111)==1);unchanged(&before);
  cases+=3;
 }
 printf("ASAN_UBSAN_PASS cases=%u\n",cases);return 0;
}
