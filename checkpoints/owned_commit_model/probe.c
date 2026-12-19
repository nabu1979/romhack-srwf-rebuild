#include "owned_commit.h"
#include <string.h>
struct svl_context epochs;struct svs_adapter adapter;struct sov_masks masks;
struct svl_batch batch;struct srt_token tail;
uint8_t records[54*24],shadow[16*24],dirty[24],kon[4],kof[4];
uint32_t writes[128][2];unsigned write_count;
static void sink(void*c,uint32_t a,uint16_t v){(void)c;if(write_count<128){writes[write_count][0]=a;writes[write_count++][1]=v;}}
static void w(uint8_t*p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
int setup(unsigned v){uint8_t voice=(uint8_t)v;memset(records,0,sizeof records);memset(shadow,0,sizeof shadow);memset(dirty,0,sizeof dirty);memset(kon,0,4);memset(kof,0,4);memset(&batch,0,sizeof batch);memset(&tail,0,sizeof tail);write_count=0;svl_init(&epochs);if(svl_session(&epochs,1)||svs_init(&adapter,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty)||svs_generation(&adapter,1)||sov_masks_init(&masks,kon,4,kof,4))return -1;
 records[v*54+29]=1;w(records+v*54+16,0);w(records+v*54+24,1);w(records+v*54+20,23);w(records+v*54+14,34);
 if(svl_observe(&epochs,v,SVL_ASSIGN)||svl_prepare(&epochs,&batch,1,&voice,1)||svl_commit(&epochs,&batch)||svs_claim(&adapter,1,v,1,0,1,23,34)){return -1;}return 0;}
int live(uint32_t de,uint32_t ce,uint32_t dn,uint32_t cn){struct oc_sink io={0,sink};return oc_live_locked(&epochs,&adapter,masks,batch.tokens[0],de,ce,dn,cn,io);}
int stop(void){return srt_stop_capture_locked(&epochs,&adapter,masks,batch.tokens[0],&tail);}
int release_commit(void){struct oc_sink io={0,sink};return oc_tail_locked(&epochs,&adapter,masks,&tail,io);}
void steal(void){svl_observe(&epochs,batch.tokens[0].voice,SVL_ASSIGN);}
void cancel(void){svl_cancel(&epochs,&batch);}
void new_session(void){svl_session(&epochs,2);svs_generation(&adapter,2);}
