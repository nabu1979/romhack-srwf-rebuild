#include "srwf_voice_lease.h"
/* Volatile byte accesses deliberately prevent synthesized libc mem intrinsics
 * in the small freestanding MIPS1 build. Bounds are fixed object sizes. */
static void zero_bytes(void *p,unsigned n){volatile uint8_t *d=(volatile uint8_t *)p;while(n--)*d++=0;}
static void copy_bytes(void *p,const void *q,unsigned n){volatile uint8_t *d=(volatile uint8_t *)p;const volatile uint8_t *s=(const volatile uint8_t *)q;while(n--)*d++=*s++;}
void svl_init(struct svl_context *c){if(c)zero_bytes(c,(unsigned)sizeof *c);}
int svl_session(struct svl_context *c,uint32_t session){
 unsigned v;if(!c||c->poisoned||!session||session<=c->session)return -1;
 c->session=session;for(v=0;v<SVL_VOICES;v++)c->slots[v].leased=0;return 0;
}
int svl_observe(struct svl_context *c,unsigned v,enum svl_mutation m){
 struct svl_slot *s;
 if(!c||c->poisoned||v>=SVL_VOICES||m<SVL_ASSIGN||m>SVL_ALLOCATION_UPDATE)return -1;
 s=&c->slots[v];if(s->epoch==UINT64_MAX){c->poisoned=1;return -1;}
 s->epoch++;s->leased=0;s->note=0;
 if(m==SVL_ASSIGN)s->active=1;
 else if(m==SVL_RELEASE||m==SVL_RESET)s->active=0;
 return 0;
}
int svl_prepare(const struct svl_context *c,struct svl_batch *b,uint64_t note,const uint8_t *voices,unsigned count){
 struct svl_batch temp;unsigned i,j;
 if(!b||b->state==2)return -1;
 b->state=0; /* failed preparation must not leave an older plan committable */
 if(!c||!voices||c->poisoned||!c->session||!note||!count||count>SVL_VOICES)return -1;
 zero_bytes(&temp,(unsigned)sizeof temp);temp.count=(uint8_t)count;temp.state=1;
 for(i=0;i<count;i++){
  unsigned v=voices[i];const struct svl_slot *s;
  if(v>=SVL_VOICES)return -1;
  for(j=0;j<i;j++)if(voices[j]==v)return -1;
  s=&c->slots[v];if(!s->epoch||!s->active||s->leased)return -1;
  temp.tokens[i].epoch=s->epoch;temp.tokens[i].note=note;temp.tokens[i].session=c->session;temp.tokens[i].voice=(uint8_t)v;
 }
 copy_bytes(b,&temp,(unsigned)sizeof temp);return 0;
}
int svl_commit(struct svl_context *c,struct svl_batch *b){
 unsigned i,j;if(!c||!b||c->poisoned||b->state!=1||!b->count||b->count>SVL_VOICES)return -1;
 for(i=0;i<b->count;i++){
  struct svl_token t=b->tokens[i];const struct svl_slot *s;
  if(t.voice>=SVL_VOICES||!t.note||!t.session||t.session!=c->session)return -1;
  for(j=0;j<i;j++)if(b->tokens[j].voice==t.voice)return -1;
  s=&c->slots[t.voice];if(!s->active||s->leased||!t.epoch||s->epoch!=t.epoch||s->epoch==UINT64_MAX)return -1;
 }
 for(i=0;i<b->count;i++){struct svl_slot *s=&c->slots[b->tokens[i].voice];s->epoch++;b->tokens[i].epoch=s->epoch;s->note=b->tokens[i].note;s->leased=1;}
 b->state=2;return 0;
}
int svl_owned(const struct svl_context *c,struct svl_token t){
 const struct svl_slot *s;
 if(!c||c->poisoned||!t.session||t.session!=c->session||t.voice>=SVL_VOICES||!t.epoch||!t.note)return 0;
 s=&c->slots[t.voice];return s->active&&s->leased&&s->epoch==t.epoch&&s->note==t.note;
}
void svl_cancel(struct svl_context *c,struct svl_batch *b){
 unsigned i;if(!b)return;
 if(c&&b->state==2&&b->count<=SVL_VOICES)for(i=0;i<b->count;i++)if(svl_owned(c,b->tokens[i]))c->slots[b->tokens[i].voice].leased=0;
 b->state=0;
}
