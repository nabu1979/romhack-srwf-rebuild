#include "fast_pitch.h"
#include <stddef.h>
void *memset(void *,int,size_t);
struct svl_context epochs;
struct svs_adapter adapter;
struct sov_masks masks;
struct svl_batch batch;
struct srt_token tail;
struct fpp_gate gate;
uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4];
uint16_t spu[192];
uint32_t serial,prior_serial;
uint32_t irq_serial;
uint16_t irq_pitch;
unsigned gate_bytes(void){return sizeof gate;}
static void w(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
int setup(unsigned v){uint8_t voice=(uint8_t)v;if(v>=24)return -1;
 memset(records,0,sizeof records);memset(shadow,0,sizeof shadow);memset(dirty,0,sizeof dirty);
 memset(kon,0,4);memset(kof,0,4);memset(spu,0x5a,sizeof spu);memset(&batch,0,sizeof batch);memset(&tail,0,sizeof tail);
 serial=prior_serial=0;fpp_init(&gate);svl_init(&epochs);
 if(svl_session(&epochs,1)||svs_init(&adapter,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty)||
    svs_generation(&adapter,1)||sov_masks_init(&masks,kon,4,kof,4))return -1;
 records[v*54+29]=1;w(records+v*54+16,0);w(records+v*54+24,1);w(records+v*54+20,23);w(records+v*54+14,34);
 if(svl_observe(&epochs,v,SVL_ASSIGN)||svl_prepare(&epochs,&batch,1,&voice,1)||svl_commit(&epochs,&batch)||
    svs_claim(&adapter,1,v,1,0,1,23,34))return -1;
 return 0;
}
int publish(void){return fpp_publish_live_locked(&gate,&epochs,&adapter,masks,batch.tokens[0],&serial);}
int apply(unsigned pitch){return fpp_apply_locked(&gate,serial,(uint16_t)pitch,spu,sizeof spu);}
int irq_apply(void){return fpp_apply_locked(&gate,irq_serial,irq_pitch,spu,sizeof spu);}
int old_apply(unsigned pitch){return fpp_apply_locked(&gate,prior_serial,(uint16_t)pitch,spu,sizeof spu);}
int apply_invalid_mmio(unsigned pitch){return fpp_apply_locked(&gate,serial,(uint16_t)pitch,(volatile uint16_t*)2,384);}
int stop_capture(void){return srt_stop_capture_locked(&epochs,&adapter,masks,batch.tokens[0],&tail);}
int publish_tail(void){prior_serial=serial;return fpp_publish_tail_locked(&gate,serial,&tail,&serial);}
void disable(void){prior_serial=serial;fpp_disable_locked(&gate);}
void steal(void){(void)svl_observe(&epochs,batch.tokens[0].voice,SVL_ASSIGN);}
void cancel(void){svl_cancel(&epochs,&batch);}
void new_session(void){(void)svl_session(&epochs,2);(void)svs_generation(&adapter,2);}
void mutate_backing(void){adapter.shadow=shadow+16;}
void poison_serial(void){gate.serial=UINT32_MAX;serial=UINT32_MAX;}
int reassign_same_tuple(void){uint8_t v=batch.tokens[0].voice;
 if(svl_observe(&epochs,v,SVL_ASSIGN))return -1;
 memset(&batch,0,sizeof batch);
 if(svl_prepare(&epochs,&batch,2,&v,1)||svl_commit(&epochs,&batch)||
    svs_claim(&adapter,1,v,2,0,1,23,34))return -1;
 return 0;
}
