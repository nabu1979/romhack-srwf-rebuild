#include "srwf_layer_native.h"
#include "srwf_layer_clock.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static struct svl_context lease;static struct svs_adapter shadow_adapter;static struct snv_binding native;
static uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4],ctx[176];
static unsigned voice=3,program_seen,calls,controls;static int mode;static unsigned level=100;
static int enter(void*p){(void)p;return 1;}static void exit_(void*p){(void)p;}
static void wr(uint8_t*p,unsigned x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
static int32_t on(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 uint8_t*r=records+54*voice;(void)p;calls++;program_seen=program;assert(velocity==127&&pan==64);
 if(mode==1)return -1;
 srwf_native_alloc_observe(voice);r[29]=1;wr(r+16,owner);wr(r+24,vab);wr(r+20,program);wr(r+14,key);if(mode==2)wr(r+30,1);return (int32_t)(1u<<voice);
}
static int values(void*p,const struct sfl_event*e,struct svs_values*v){(void)p;v->left=(uint16_t)level;v->right=200;v->pitch=e->pitch;v->adsr1=0x27ff;v->adsr2=0xcfaa;return 0;}
static int control(void*p,const struct sfl_event*e){(void)p;controls++;level=e->value;return 0;}
static uint32_t state_ids[32];static unsigned state_wheels[32],state_count;
static int state_values(void*p,const struct sfl_event*e,uint32_t id,unsigned wheel,uint32_t phase,struct svs_values*v){
 (void)p;assert(state_count<32);state_ids[state_count]=id;state_wheels[state_count++]=wheel;
 v->left=(uint16_t)(wheel*100+(phase>>24));v->right=200;v->pitch=e->pitch;v->adsr1=0x27ff;v->adsr2=0xcfaa;return 0;
}
int main(void){
 struct sov_masks masks;struct snv_api api={0,enter,exit_,on};struct sln_adapter a;
 struct sln_values val={0,values,control};struct sln_region regions[2];struct sfl_event e,c;unsigned i;uint8_t before[384],rb[1296];
 memset(regions,0,sizeof regions);for(i=0;i<16;i++){regions[0].native_program[i]=-1;regions[1].native_program[i]=-1;}
 regions[0].source_program=0;regions[0].sample=0;regions[0].key_high=127;regions[0].native_program[0]=4;
 regions[1].source_program=0;regions[1].sample=0;regions[1].key_high=127;regions[1].native_program[0]=5;
 svl_init(&lease);assert(!svl_session(&lease,1));assert(!svs_init(&shadow_adapter,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&shadow_adapter,1));assert(!sov_masks_init(&masks,kon,4,kof,4));
 ctx[0x26]=1;snv_observer_bind(&lease);assert(!snv_init(&native,&lease,&shadow_adapter,masks,api,ctx,1,2,1));
 sln_init(&a);assert(!sln_bind(&a,&native,regions,2,val,1));memset(&e,0,sizeof e);e.kind=SFL_NOTE;e.key=60;e.velocity=100;e.pitch=4096;
 assert(!sln_on(&a,1,1,&e));assert(program_seen==4);e.region=1;voice=4;assert(!sln_on(&a,1,2,&e));assert(program_seen==5);assert(a.notes[0].live&&a.notes[1].live);
 memset(&c,0,sizeof c);c.kind=SFL_CONTROLLER;c.controller=7;c.value=70;assert(!sln_control(&a,1,&c));assert(controls==1&&shadow[3*16]==70&&shadow[4*16]==70);
 /* Foreign reuse, even same tuple, must never be refreshed or keyed off. */
 srwf_native_alloc_observe(3);memcpy(before,shadow,sizeof before);memcpy(rb,records,sizeof rb);c.value=40;assert(!sln_control(&a,1,&c));assert(!memcmp(before+3*16,shadow+3*16,16));assert(!memcmp(rb+3*54,records+3*54,54));assert(a.stolen==1);
 sln_off(&a,1,1);assert(!memcmp(rb+3*54,records+3*54,54));
 memcpy(before,shadow,sizeof before);memcpy(rb,records,sizeof rb);sln_cancel(&a,2);assert(!memcmp(before,shadow,sizeof before)&&!memcmp(rb,records,sizeof rb));assert(sln_on(&a,2,3,&e)==-1);
 /* Exhaustion is an explicit drop, not a binding fault or foreign rollback. */
 mode=1;assert(!sln_on(&a,1,3,&e));assert(a.dropped==1&&!a.fault);mode=0;
 e.region=9;i=calls;assert(sln_on(&a,1,4,&e)==-1&&calls==i);e.region=1;e.channel=1;assert(sln_on(&a,1,4,&e)==-1&&calls==i);e.channel=0;
 sln_cancel(&a,1);assert(!a.notes[1].live);assert(sln_on(&a,1,4,&e)==-1);assert(!memcmp(rb+3*54,records+3*54,54));
 assert(!sln_bind(&a,&native,regions,2,val,2));assert(sln_on(&a,1,4,&e)==-1);voice=4;assert(!sln_on(&a,2,4,&e));assert(sln_on(&a,2,4,&e)==-1);
 sln_cancel(&a,2);
 assert(!sln_tail_mode(&a,1));assert(!sln_bind(&a,&native,regions,2,val,3));voice=4;assert(!sln_on(&a,3,5,&e));
 wr(records+4*54+30,1);sln_off(&a,3,5);assert(a.fault&&a.notes[0].live&&native.valid[4]);
 assert(sln_bind(&a,&native,regions,2,val,4)==-1);sln_cancel(&a,3);assert(a.notes[0].live&&native.valid[4]);
 wr(records+4*54+30,0);a.fault=0; /* explicit test-only removal of native conflict */
 sln_off(&a,3,5);assert(a.tails[4].token.valid);memcpy(before,shadow,sizeof before);dirty[4]=0;
 c.value=30;assert(!sln_control(&a,3,&c));assert(shadow[4*16]==30&&dirty[4]==5);assert(!memcmp(before+4*16+8,shadow+4*16+8,4));
 srwf_native_alloc_observe(4);memcpy(before,shadow,sizeof before);memcpy(rb,records,sizeof rb);c.value=20;assert(!sln_control(&a,3,&c));assert(!memcmp(before,shadow,sizeof before)&&!memcmp(rb,records,sizeof rb));
 sln_cancel(&a,3);
 { /* Identical events are different voices: CC1 is not a channel default. */
  unsigned k;assert(!sln_bind(&a,&native,regions,2,val,4));assert(!sln_state_values(&a,state_values));
  c.controller=1;c.value=64;assert(!sln_control(&a,4,&c)); /* No existing voice. */
  voice=6;assert(!sln_on(&a,4,6,&e));assert(state_wheels[state_count-1]==0);
  assert(!sln_control(&a,4,&c));assert(state_wheels[state_count-1]==1);
  voice=7;assert(!sln_on(&a,4,7,&e));assert(state_wheels[state_count-1]==0);
  assert(sln_state_values(&a,0)==-1);state_count=0;assert(!sln_refresh(&a,4,0x02000000));
  assert(state_count==2&&state_ids[0]==6&&state_ids[1]==7&&state_wheels[0]==1&&state_wheels[1]==0);
  assert(shadow[6*16]==102&&shadow[7*16]==2);
  sln_off(&a,4,6);assert(a.tails[6].token.valid&&a.tails[6].wheel_gate==1);
  c.value=0;assert(!sln_control(&a,4,&c));assert(!a.tails[6].wheel_gate);
  srwf_native_alloc_observe(6);memcpy(before,shadow,sizeof before);k=state_count;
  assert(!sln_refresh(&a,4,0x03000000));assert(state_count==k+1&&!memcmp(before+6*16,shadow+6*16,16));
  sln_cancel(&a,4);assert(sln_refresh(&a,4,0)==-1);
 }
 { /* Actual v2 decoder -> source clock -> adapter -> guarded native path. */
  struct sln_adapter linked;struct slc_player clock;struct slc_io io;
  struct sfl_stream first,steady;struct sfl_region profile[2]={{0,0},{0,0}};
  struct srwf_source_tempo tempo;struct srwf_source_tempo_segment segment={100,480000};
  uint8_t fa[39]={83,70,83,67,2,0,0,0,224,1,0,0,0,0,0,0,4,0,0,0,1,0,0,0,11,0,0,0,0,16,60,100,0,0,0,16,0,0,1};
  uint8_t sa[39];uint32_t gen;
  memcpy(sa,fa,sizeof sa);sa[36]=1;
  assert(!sfl_open(&first,fa,sizeof fa,1,1,profile,2));assert(!sfl_open(&steady,sa,sizeof sa,1,1,profile,2));
  assert(!srwf_source_tempo_init(&tempo,&segment,1,480,0,0,25600));
  sln_init(&linked);slc_init(&clock);io.context=&linked;io.on=sln_on;io.off=sln_off;io.control=sln_control;io.cancel=sln_cancel;
  assert(!slc_start(&clock,&first,&steady,&tempo,0,native.last_note,io,&gen));assert(!sln_bind(&linked,&native,regions,2,val,gen));
  voice=4;assert(!slc_step(&clock,gen,100,0));assert(program_seen==4);
  srwf_native_alloc_observe(4);memcpy(rb,records,sizeof rb);memcpy(before,shadow,sizeof before);
  voice=5;assert(!slc_step(&clock,gen,100,0));assert(program_seen==5);
  assert(!memcmp(rb+4*54,records+4*54,54)&&!memcmp(before+4*16,shadow+4*16,16));
  assert(!slc_stop(&clock,gen));assert(!memcmp(rb+4*54,records+4*54,54));
 }
 { /* Native allocation succeeded, post-claim apply failed: do not forget. */
  struct sln_adapter failed;uint32_t id=native.last_note+1;
  sln_init(&failed);assert(!sln_bind(&failed,&native,regions,2,val,99));
  voice=8;mode=2;assert(sln_on(&failed,99,id,&e)==-1);
  assert(failed.fault&&failed.unresolved&&failed.notes[0].live&&native.valid[8]);
  sln_cancel(&failed,99);assert(failed.bound&&failed.notes[0].live&&native.valid[8]);
  wr(records+8*54+30,0);sln_cancel(&failed,99);
  assert(!failed.notes[0].live&&!native.valid[8]&&failed.bound&&failed.unresolved);
  assert(sln_bind(&failed,&native,regions,2,val,100)==-1);
  mode=0;native.fault=0; /* Test fixture only: all known tokens were retired. */
 }
 puts("layer/native adapter: region mapping, current leases, foreign ABA, drops and generations passed");return 0;
}
