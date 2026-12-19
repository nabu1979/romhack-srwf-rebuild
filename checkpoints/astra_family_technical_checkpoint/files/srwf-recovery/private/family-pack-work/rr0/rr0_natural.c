#include "rr0_natural.h"
static void zero(void*p,unsigned n){volatile uint8_t*d=p;while(n--)*d++=0;}
uint32_t rrn_interval_lower(uint16_t previous,uint16_t current){
 uint32_t lines;if(current<=previous||current-previous<=2)return 0;
 lines=(uint32_t)current-previous-2;if(lines>1024)lines=1024;
 return ((lines*3406u-1u)*588u)/715909u;
}
uint32_t rrn_timer2_lower(uint16_t previous,uint16_t current){
 return current>previous?((uint32_t)current-previous-1u)/96u:0;
}
void rrn_clock_begin(struct rrn_clock*c,struct rrn_stamp s){
 if(!c)return;
 c->previous=s.count;c->domain=s.domain;c->elapsed_lower=0;c->source=s.source;c->valid=(uint8_t)(s.qualified==1&&s.domain!=0&&(s.source==RRN_HBLANK||s.source==RRN_OWNED_TIMER2_DIV8));
}
uint32_t rrn_clock_observe(struct rrn_clock*c,struct rrn_stamp s){
 uint32_t add;if(!c)return 0;
 if(!c->valid||s.qualified!=1||!s.domain||s.domain!=c->domain||s.source!=c->source){rrn_clock_begin(c,s);return 0;}
 add=c->source==RRN_HBLANK?rrn_interval_lower(c->previous,s.count):rrn_timer2_lower(c->previous,s.count);c->previous=s.count;
 c->elapsed_lower=UINT32_MAX-c->elapsed_lower<add?UINT32_MAX:c->elapsed_lower+add;return c->elapsed_lower;
}
static int same(struct rrn_identity a,struct rrn_identity b){return a.epoch==b.epoch&&a.note==b.note&&a.session==b.session&&a.bank_generation==b.bank_generation&&a.sample_certificate==b.sample_certificate&&a.voice==b.voice;}
static int valid(struct rrn_identity t){return t.epoch&&t.note&&t.session&&t.bank_generation&&t.sample_certificate&&t.voice<24;}
static int check(struct rrn_gate*g,uint32_t serial,struct rrn_identity t,int owned){
 if(!g||!serial||serial!=g->serial||g->poisoned||!same(g->identity,t))return RRN_NO_AUTHORITY;
 if(owned!=1){g->phase=RRN_STALE;return RRN_NO_AUTHORITY;}return RRN_WAIT;
}
void rrn_init(struct rrn_gate*g){if(g)zero(g,sizeof *g);}
int rrn_begin(struct rrn_gate*g,struct rrn_identity t,uint32_t*out){
 if(!g||!out||!valid(t)||g->poisoned||!(g->phase==RRN_IDLE||g->phase==RRN_DONE||g->phase==RRN_STALE))return RRN_ERROR;
 if(g->serial==UINT32_MAX){g->poisoned=1;return RRN_ERROR;}
 g->identity=t;g->serial++;g->phase=RRN_QUEUED;g->gate_requested=0;zero(&g->clock,sizeof g->clock);*out=g->serial;return RRN_WAIT;
}
int rrn_post_flush(struct rrn_gate*g,uint32_t serial,struct rrn_identity t,int owned,uint32_t witness,uint32_t on,uint32_t off,struct rrn_stamp s){
 int r=check(g,serial,t,owned);uint32_t bit;if(r)return r;
 if(g->phase!=RRN_QUEUED||!witness||witness<=g->flush_witness)return RRN_ERROR;
 bit=1u<<t.voice;
 if((on|off)&bit)return RRN_ERROR;
 rrn_clock_begin(&g->clock,s);g->flush_witness=witness;g->phase=RRN_POST_FLUSH;return RRN_WAIT;
}
int rrn_request_gate(struct rrn_gate*g,uint32_t serial,struct rrn_identity t,int owned){
 int r=check(g,serial,t,owned);if(r)return r;
 if(g->phase!=RRN_QUEUED&&g->phase!=RRN_POST_FLUSH)return RRN_ERROR;
 g->gate_requested=1;return RRN_WAIT;
}
int rrn_observe(struct rrn_gate*g,uint32_t serial,struct rrn_identity t,int owned,struct rrn_stamp s,uint32_t endx,uint32_t on,uint32_t off){
 int r=check(g,serial,t,owned);uint32_t bit,elapsed;if(r)return r;
 if(g->phase==RRN_QUEUED||g->phase==RRN_ISSUED)return RRN_WAIT;
 if(g->phase!=RRN_POST_FLUSH)return RRN_ERROR;
 bit=1u<<t.voice;if((on|off)&bit){g->phase=RRN_FAILED;return RRN_ERROR;}
 elapsed=rrn_clock_observe(&g->clock,s);
 if(!g->clock.valid||elapsed<8||!g->gate_requested||!(endx&bit))return RRN_WAIT;
 g->phase=RRN_ISSUED;return RRN_NATURAL_RELEASE;
}
int rrn_force(struct rrn_gate*g,uint32_t serial,struct rrn_identity t,int owned){
 int r=check(g,serial,t,owned);if(r)return r;
 if(g->phase==RRN_ISSUED)return RRN_WAIT;
 if(g->phase!=RRN_QUEUED&&g->phase!=RRN_POST_FLUSH&&g->phase!=RRN_FAILED)return RRN_ERROR;
 g->phase=RRN_ISSUED;return RRN_FORCE_RELEASE;
}
int rrn_ack(struct rrn_gate*g,uint32_t serial,int native_result){
 if(!g||!serial||serial!=g->serial||g->poisoned||g->phase!=RRN_ISSUED)return RRN_ERROR;
 if(native_result<0){g->phase=RRN_FAILED;return RRN_ERROR;}
 g->phase=(uint8_t)(native_result?RRN_STALE:RRN_DONE);return RRN_WAIT;
}
