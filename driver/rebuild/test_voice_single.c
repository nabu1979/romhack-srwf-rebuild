#include "voice_single.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int same(struct svl_token a,struct svl_token b){
 return a.epoch==b.epoch&&a.note==b.note&&a.session==b.session&&a.voice==b.voice;
}
int main(void){
 unsigned voice,scenario;unsigned cases=0;
 for(voice=0;voice<=24;voice++)for(scenario=0;scenario<12;scenario++){
  struct svl_context a={0},b;struct svl_batch x={0},y;
  unsigned char sentinel[sizeof y.tokens- sizeof y.tokens[0]];
  uint8_t v=(uint8_t)voice;uint64_t note=99;int rx,ry;
  a.session=7;if(voice<24){a.slots[voice].epoch=42;a.slots[voice].active=1;}
  memset(&y,0xa5,sizeof y);y.state=0;memcpy(sentinel,&y.tokens[1],sizeof sentinel);
  if(scenario==1)a.poisoned=1;
  if(scenario==2)a.session=0;
  if(scenario==3)note=0;
  if(voice<24){
   if(scenario==4)a.slots[voice].active=0;
   if(scenario==5)a.slots[voice].leased=1;
   if(scenario==6)a.slots[voice].epoch=0;
   if(scenario==7)a.slots[voice].epoch=UINT64_MAX;
  }
  if(scenario==8)x.state=y.state=2;
  b=a;rx=svl_prepare(&a,&x,note,&v,1);ry=srv_prepare_one(&b,&y,note,voice);
  assert(rx==ry&&x.state==y.state);assert(!memcmp(sentinel,&y.tokens[1],sizeof sentinel));
  if(!rx){
   assert(x.count==y.count&&same(x.tokens[0],y.tokens[0]));
   if(scenario==9){a.session++;b.session++;}
   if(scenario==10&&voice<24){a.slots[voice].epoch++;b.slots[voice].epoch++;}
   if(scenario==11&&voice<24){a.slots[voice].leased=1;b.slots[voice].leased=1;}
   assert(svl_commit(&a,&x)==svl_commit(&b,&y));
   assert(!memcmp(&a,&b,sizeof a)&&x.state==y.state&&same(x.tokens[0],y.tokens[0]));
  }
  cases++;
 }
 assert(srv_prepare_one(0,0,1,0)==-1);
 printf("PASS %u single-voice prepare/commit differential cases\n",cases);
}
