/* Reuse the existing fake-native safety fixture, then test actual profile bridge. */
#define main adapter_baseline_main
#include "test_layer_native.c"
#undef main
#include "srwf_layer_profile_native.h"
int main(void){
 struct sln_adapter a;struct slp_state state;struct sln_region mapping[2];
 struct slp_region rr[2]={{0,0,0,127,0,0,7,0,0,41987},{0,0,0,127,0,0,7,0,0,41986}};
 struct slp_keyfit kk[2]={{0,60,0x27ff,0xcfaa},{1,60,0x17ff,0xafaa}};
 const struct slp_bend bb[1]={{0,4096}};uint8_t vel[1][128],ranges[1]={0};
 struct slp_profile p={rr,kk,bb,(const uint8_t(*)[128])vel,ranges,2,2,1,1,1};
 struct sfl_event e={0},c={0};unsigned i,ch;uint32_t id;uint16_t pitch_a,pitch_b;
 adapter_baseline_main();
 for(i=0;i<128;i++)vel[0][i]=(uint8_t)(i?i:1);
 memset(mapping,0,sizeof mapping);for(i=0;i<2;i++){mapping[i].key_high=127;for(ch=0;ch<16;ch++)mapping[i].native_program[ch]=-1;mapping[i].native_program[0]=(int16_t)(4+i);}
 assert(!slp_init(&state,&p));sln_init(&a);assert(!slp_native_bind(&a,&native,mapping,2,&state,50));assert(!sln_tail_mode(&a,1));
 id=native.last_note+1;e.kind=SFL_NOTE;e.velocity=100;e.key=60;e.pitch=4096;voice=10;
 assert(!sln_on(&a,50,id,&e));assert(shadow[10*16+4]==0&&shadow[10*16+5]==16);
 c.kind=SFL_CONTROLLER;c.controller=1;c.value=127;assert(!sln_control(&a,50,&c));
 pitch_a=(uint16_t)(shadow[10*16+4]|shadow[10*16+5]<<8);assert(pitch_a<4096);
 voice=11;assert(!sln_on(&a,50,id+1,&e));pitch_b=(uint16_t)(shadow[11*16+4]|shadow[11*16+5]<<8);assert(pitch_b==4096); /* no channel mod inheritance */
 voice=12;e.region=1;assert(!sln_on(&a,50,id+2,&e));assert(shadow[12*16+4]==shadow[10*16+4]); /* ungated always on */
 assert(!sln_refresh(&a,50,0x80000000u));assert((shadow[10*16+4]|shadow[10*16+5]<<8)>4096);assert((shadow[11*16+4]|shadow[11*16+5]<<8)==4096);
 sln_off(&a,50,id);assert(a.tails[10].token.valid);dirty[10]=0;c.value=0;assert(!sln_control(&a,50,&c));
 assert((shadow[10*16+4]|shadow[10*16+5]<<8)==4096&&dirty[10]==5);assert((shadow[12*16+4]|shadow[12*16+5]<<8)>4096);
 assert(shadow[10*16+8]==0xff&&shadow[10*16+9]==0x27);sln_cancel(&a,50);
 mapping[0].sample=1;assert(slp_native_bind(&a,&native,mapping,2,&state,51)==-1);
 puts("dynamic profile/native bridge: onset, CC1 existing voices/tails, ungated region, explicit phase passed");return 0;
}
