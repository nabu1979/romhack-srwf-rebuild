/* Candidate-local: selected custom dispatcher services native volume ramp bit 0x20. Init still requires zero flags; all other flags remain forbidden. */
#include "srwf_native_voice.h"
static struct svl_context *observer;
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t rd32(const uint8_t*p){return (uint32_t)rd(p)|((uint32_t)rd(p+2)<<16);}
static void wr(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
void snv_observer_bind(struct svl_context *p){observer=p;}
void srwf_native_alloc_observe(unsigned v){if(observer&&v<24)(void)svl_observe(observer,v,SVL_ASSIGN);}
static int values(struct svs_values v){return v.left<=0x3fff&&v.right<=0x3fff&&v.pitch&&v.pitch<=0x3fff;}
static void leave(struct snv_binding*b,int enabled){if(enabled==1)b->api.exit(b->api.opaque);}
int snv_init(struct snv_binding*b,struct svl_context*l,struct svs_adapter*s,
 struct sov_masks m,struct snv_api a,uint8_t*c,uint32_t session,uint16_t owner,uint16_t vab){
 unsigned i;
 if(!b||!l||!s||!c||!m.kon||!m.kof||!a.enter||!a.exit||!a.keyon||owner>=5||vab>=16||!session||l->session!=session||s->generation!=session||l->poisoned||c[0x26]!=vab||rd32(c+0x98))return -1;
 b->epochs=l;b->shadow=s;b->masks=m;b->api=a;b->seq_context=c;b->owner=owner;b->vab=vab;b->session=session;b->last_note=0;b->fault=0;
 for(i=0;i<24;i++)b->valid[i]=0;
 return 0;
}
int snv_note_on(struct snv_binding*b,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan,struct svs_values x,uint32_t note){
 uint64_t before[24];struct svl_batch batch;uint8_t channel,voice=0;uint16_t vol;int enabled,result=-2;int32_t mask;unsigned i;volatile uint8_t*z;
 if(!b||b->fault||program>=128||key>127||!velocity||velocity>127||pan>127||!note||note<=b->last_note||!values(x))return -1;
 enabled=b->api.enter(b->api.opaque);
 if(b->epochs->session!=b->session||b->shadow->generation!=b->session||b->epochs->poisoned||observer!=b->epochs||b->seq_context[0x26]!=b->vab||(rd32(b->seq_context+0x98)&~0x20u)){leave(b,enabled);return -1;}
 for(i=0;i<24;i++)before[i]=b->epochs->slots[i].epoch;
 channel=b->seq_context[0x17];vol=rd(b->seq_context+0x60);
 b->seq_context[0x17]=0;wr(b->seq_context+0x60,127);
 mask=b->api.keyon(b->api.opaque,b->owner,b->vab,program,key,velocity,pan);
 b->seq_context[0x17]=channel;wr(b->seq_context+0x60,vol);
 if(mask==0||mask==-1){leave(b,enabled);return mask==-1?1:-1;}
 if(mask<0||((uint32_t)mask&0xff000000u)||((uint32_t)mask&((uint32_t)mask-1)))goto uncertain;
 while(!((uint32_t)mask&(1u<<voice)))voice++;
 if(b->epochs->slots[voice].epoch<=before[voice])goto uncertain;
 z=(volatile uint8_t *)&batch;for(i=0;i<sizeof batch;i++)z[i]=0;
 if(svl_prepare(b->epochs,&batch,note,&voice,1))goto uncertain;
 if(svs_claim(b->shadow,b->session,voice,note,b->owner,b->vab,program,key))goto uncertain;
 if(svl_commit(b->epochs,&batch))goto uncertain;
 b->notes[voice]=batch.tokens[0];b->valid[voice]=1;
 if(sov_apply_locked(b->epochs,b->shadow,b->notes[voice],x))goto uncertain;
 b->last_note=note;result=0;
 leave(b,enabled);return result;
uncertain:
 b->fault=1;leave(b,enabled);return -2;
}
int snv_apply(struct snv_binding*b,uint32_t note,struct svs_values x){
 unsigned i;int enabled,r=1;if(!b||!note||!values(x))return -1;
 enabled=b->api.enter(b->api.opaque);
 for(i=0;i<24;i++)if(b->valid[i]&&b->notes[i].note==note){if(!svl_owned(b->epochs,b->notes[i])||!svs_owned(b->shadow,b->session,i,note)){b->valid[i]=0;r=1;}else r=sov_apply_locked(b->epochs,b->shadow,b->notes[i],x);break;}
 leave(b,enabled);return r;
}
int snv_note_off(struct snv_binding*b,uint32_t note){
 unsigned i;int enabled,r=1;if(!b||!note)return -1;
 enabled=b->api.enter(b->api.opaque);
 for(i=0;i<24;i++)if(b->valid[i]&&b->notes[i].note==note){if(!svl_owned(b->epochs,b->notes[i])||!svs_owned(b->shadow,b->session,i,note))r=1;else r=sov_stop_locked(b->epochs,b->shadow,b->masks,b->notes[i]);b->valid[i]=0;break;}
 leave(b,enabled);return r;
}
