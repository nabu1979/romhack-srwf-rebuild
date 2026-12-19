#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "layer_profile_v2.h"
static uint8_t vel[1][128],ranges[1]={0};
static struct slp_region regions[1]={{0,0,0,127,171,0,7,0,0,0}};
static struct slp_keyfit keys[1]={{0,60,0x1234,0x5678}};
static struct slp_bend bends[1]={{0,4096}};
static struct slp_profile profile={regions,keys,bends,vel,ranges,1,1,1,1,1};
static struct sfl_event e={.kind=SFL_NOTE,.key=60,.velocity=127};
static void unchanged(struct slp_state*s,struct slp2_effect*fx){struct svs_values out={1,2,3,4,5},before=out;assert(slp2_values_effect(s,&e,4096,0,fx,&out)<0);assert(!memcmp(&out,&before,sizeof out));}
int main(void){struct slp_state s;struct slp2_effect_entry entry={2914751,2914751,1,0,170};struct slp2_effect fx={&entry,1,SLP2_EFFECT_LINEAR_MATRIX_V1};struct svs_values a,b;unsigned i,j;for(i=0;i<128;i++)vel[0][i]=127;assert(!slp2_init(&s,&profile));
 for(i=0;i<255;i++)for(j=0;j<128;j++){s.master_left=j;s.master_right=127-j;assert(!slp2_values(&s,&e,4096,i,&a));assert(!slp2_values_effect(&s,&e,4096,i,0,&b));assert(!memcmp(&a,&b,sizeof a));entry.active=0;assert(!slp2_values_effect(&s,&e,4096,i,&fx,&b));assert(!memcmp(&a,&b,sizeof a));entry.active=1;assert(!slp2_values_effect(&s,&e,4096,i,&fx,&b));assert(b.pitch==4096&&b.adsr1==0x1234&&b.adsr2==0x5678);}
 /* Three certified-source coefficient shapes through the actual calculator;
  * independent uint64 rational oracle in tests, not the production helper. */
 {static const uint32_t q[3][2]={{2914751,2914751},{22859259,22793723},{22793723,22859259}};unsigned k;
  for(k=0;k<3;k++){entry.left_q16=q[k][0];entry.right_q16=q[k][1];for(i=0;i<255;i++)for(j=0;j<128;j++){
   unsigned attenuation=174*4+i,den,man;uint64_t left,right;if(attenuation>1023)attenuation=1023;
   man=(attenuation&63)^127;den=127u<<((attenuation>>6)+2);left=((uint64_t)man*q[k][0]+den/2)/den;right=((uint64_t)man*q[k][1]+den/2)/den;
   s.master_left=j;s.master_right=127-j;assert(!slp2_values_effect(&s,&e,4096,i,&fx,&b));assert(b.left==left*j/127&&b.right==right*(127-j)/127);
  }}entry.left_q16=entry.right_q16=2914751;
 }
 s.master_left=s.master_right=127;assert(!slp2_values_effect(&s,&e,4096,0,&fx,&a));assert(a.left==a.right&&a.left>0);
 s.channels[0].pan=1;unchanged(&s,&fx);s.channels[0].pan=255;
 entry.minimum_tl=255;unchanged(&s,&fx);entry.minimum_tl=170;
 entry.active=2;unchanged(&s,&fx);entry.active=1;
 entry.left_q16=22860001u;unchanged(&s,&fx);entry.left_q16=2914751;
 fx.count=2;unchanged(&s,&fx);fx.count=1;fx.policy=0;unchanged(&s,&fx);fx.policy=SLP2_EFFECT_LINEAR_MATRIX_V1;
 e.sample=1;unchanged(&s,&fx);e.sample=0;
 regions[0].tl=0;entry.minimum_tl=0;entry.left_q16=entry.right_q16=22860000;unchanged(&s,&fx);
 puts("isolated effect ABI: 32640 legacy-null/inactive equivalence and effect cases, rejection and output preservation pass");return 0;}
