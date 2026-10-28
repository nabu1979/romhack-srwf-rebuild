#include "srwf_layer_profile.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t velocity[1][128],ranges[1]={0};
static struct slp_region regions[2]={{0,0,0,127,0,0,7,0,0,0},{0,0,0,127,40,31,6,0,0,1}};
static struct slp_keyfit keys[2]={{0,60,11,12},{1,60,21,22}};
static struct slp_bend bends[1]={{0,4096}};
int main(void){
 struct slp_profile p={regions,keys,bends,(const uint8_t(*)[128])velocity,ranges,2,2,1,1,1};
 struct slp_state s,before;struct sfl_event e={0},c={0};struct svs_values a,b,old;unsigned i;
 for(i=0;i<128;i++)velocity[0][i]=(uint8_t)(i?i:1);
 assert(!slp_init(&s,&p));assert(s.channels[0].combined==127&&s.channels[0].pan==255);
 e.kind=SFL_NOTE;e.key=60;e.velocity=100;e.pitch=4096;
 assert(!slp_values(&s,&e,1,0,&a));e.region=1;assert(!slp_values(&s,&e,0,0,&b));
 assert(a.adsr1==11&&b.adsr1==21&&a.left!=b.left);assert(slp_onset_mod(&s,0)==1&&slp_onset_mod(&s,1)==0);
 c.kind=SFL_CONTROLLER;c.controller=7;c.value=127;assert(!slp_control(&s,&c));assert(s.channels[0].combined==126);
 c.controller=1;before=s;assert(slp_control(&s,&c)==1);assert(!memcmp(&s,&before,sizeof s));
 {const unsigned diag[5]={0,5,6,98,99};before=s;for(i=0;i<5;i++){c.controller=(uint8_t)diag[i];c.value=127;assert(!slp_control(&s,&c));assert(!memcmp(&s,&before,sizeof s));}}
 c.controller=11;c.value=0;assert(!slp_control(&s,&c));assert(!slp_values(&s,&e,0,0,&b));assert(b.left<=a.left);
 c.controller=32;c.value=1;assert(slp_control(&s,&c)==-1);c.kind=SFL_PROGRAM;c.program=127;assert(!slp_control(&s,&c));assert(s.channels[0].program==0);
 old=b;e.key=61;assert(slp_values(&s,&e,0,0,&b)==-1);assert(!memcmp(&b,&old,sizeof b));e.key=60;
 e.sample=1;assert(slp_values(&s,&e,0,0,&b)==-1);e.sample=0;
 before=s;regions[0].lfo=(uint16_t)((21u<<11)|(4u<<8));assert(slp_init(&s,&p)==-1);assert(!memcmp(&s,&before,sizeof s));regions[0].lfo=0;
 keys[1].region=0;assert(slp_init(&s,&p)==-1);keys[1].region=1;
 ranges[0]=2;assert(slp_init(&s,&p)==-1);ranges[0]=0;
 bends[0].q12=4095;assert(slp_init(&s,&p)==-1);bends[0].q12=4096;
 velocity[0][3]=0;assert(slp_init(&s,&p)==-1);velocity[0][3]=3;
 assert(!slp_init(&s,&p));assert(slp_values(&s,&e,2,0,&b)==-1);
 puts("layer profile: shared-sample region identity, explicit mod, complete validation passed");return 0;
}
