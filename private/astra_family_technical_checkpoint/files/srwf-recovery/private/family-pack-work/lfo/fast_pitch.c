#include "fast_pitch.h"
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t*p,uint16_t x){volatile uint8_t*q=p;q[0]=(uint8_t)x;q[1]=(uint8_t)(x>>8);}
static void copy(void*p,const void*q,unsigned n){volatile uint8_t*d=p;const volatile uint8_t*s=q;while(n--)*d++=*s++;}
static int masks_ok(struct sov_masks m){uintptr_t a=(uintptr_t)m.kon,b=(uintptr_t)m.kof;return a&&b&&(a>b?a-b:b-a)>=4;}
static uint16_t own_pending(const uint8_t*p,unsigned v){return rd(p+(v<16?0:2))&(uint16_t)(1u<<(v&15));}
static int live_ok(struct svl_context*l,struct svs_adapter*s,struct sov_masks m,struct svl_token t){
 const uint8_t*r;
 if(!masks_ok(m)||!l||!s||!s->records||!s->shadow||!s->dirty||t.note>UINT32_MAX||
    !svl_owned(l,t)||!svs_owned(s,t.session,t.voice,(uint32_t)t.note))return 0;
 r=s->records+54*t.voice;
 return !rd(r+30)&&!rd(r+42)&&!own_pending(m.kon,t.voice)&&!own_pending(m.kof,t.voice);
}
static int backing_ok(const struct fpp_gate*g){return g->epochs&&g->adapter&&masks_ok(g->masks)&&
 g->records&&g->shadow&&g->dirty&&g->adapter->records==g->records&&
 g->adapter->shadow==g->shadow&&g->adapter->dirty==g->dirty;}
void fpp_init(struct fpp_gate*g){volatile uint8_t*p=(volatile uint8_t*)g;unsigned n;if(!g)return;n=sizeof *g;while(n--)*p++=0;}
int fpp_publish_live_locked(struct fpp_gate*g,struct svl_context*l,struct svs_adapter*s,
 struct sov_masks m,struct svl_token t,uint32_t*out){
 if(!g||!out||g->enabled||g->poisoned||g->serial==UINT32_MAX||!live_ok(l,s,m,t))return -1;
 g->epochs=l;g->adapter=s;g->masks=m;g->records=s->records;g->shadow=s->shadow;g->dirty=s->dirty;
 copy(&g->live,&t,sizeof t);g->serial++;g->kind=1;g->enabled=1;*out=g->serial;return 0;
}
int fpp_publish_tail_locked(struct fpp_gate*g,uint32_t serial,const struct srt_token*t,uint32_t*out){
 if(!g||!t||!out||!g->enabled||g->poisoned||g->kind!=1||!serial||serial!=g->serial||
    g->serial==UINT32_MAX||!backing_ok(g)||g->live.epoch==UINT64_MAX||
    t->epoch!=g->live.epoch+1||t->session!=g->live.session||t->voice!=g->live.voice||t->note!=g->live.note||
    !srt_owned_locked(g->epochs,g->adapter,g->masks,t))return -1;
 copy(&g->tail,t,sizeof *t);g->serial++;g->kind=2;*out=g->serial;return 0;
}
void fpp_disable_locked(struct fpp_gate*g){
 if(!g)return;
 g->enabled=0;
 if(g->serial==UINT32_MAX){g->poisoned=1;return;}
 g->serial++;
}
int fpp_apply_locked(struct fpp_gate*g,uint32_t serial,uint16_t pitch,
 volatile uint16_t*spu,uint32_t bytes){
 unsigned v;uint8_t d;
 if(!g||!pitch||pitch>0x3fff||!spu||((uintptr_t)spu&1u)||bytes<384||
    (uintptr_t)spu>UINTPTR_MAX-384u)return -1;
 if(!g->enabled||g->poisoned||!serial||serial!=g->serial||!backing_ok(g))return 1;
 if(g->kind==1){if(!live_ok(g->epochs,g->adapter,g->masks,g->live))return 1;v=g->live.voice;}
 else if(g->kind==2){if(!srt_owned_locked(g->epochs,g->adapter,g->masks,&g->tail))return 1;v=g->tail.voice;}
 else return -1;
 d=g->dirty[v];if(d&~0x3du)return -1;
 /* All rejection checks precede writes. These volatile stores remain ordered.
  * The caller must not let allocator/Flush interleave within this transaction. */
 wr(g->shadow+16*v+4,pitch);
 if(g->kind==1)wr(g->records+54*v+4,pitch);
 spu[8*v+2]=pitch;
 *(volatile uint8_t*)(g->dirty+v)=(uint8_t)(d&~4u);
 return 0;
}
