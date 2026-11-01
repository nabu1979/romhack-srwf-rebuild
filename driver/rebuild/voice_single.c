#include "voice_single.h"
int srv_prepare_one(const struct svl_context*c,struct svl_batch*b,uint64_t note,unsigned voice){
 const struct svl_slot*s;
 if(!b||b->state==2)return -1;
 b->state=0;
 if(!c||c->poisoned||!c->session||!note||voice>=SVL_VOICES)return -1;
 s=&c->slots[voice];
 if(!s->epoch||!s->active||s->leased)return -1;
 b->tokens[0].epoch=s->epoch;b->tokens[0].note=note;
 b->tokens[0].session=c->session;b->tokens[0].voice=(uint8_t)voice;
 b->count=1;b->state=1;return 0;
}
