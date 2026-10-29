#include "layer_strict.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static struct svl_context lease;static struct svs_adapter shadow_adapter;static struct snv_binding native;
static struct sln_adapter layer;static struct slc_player clock_;static struct lsp_policy policy;
static uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4],ctx[176],wire[128],groups[8];
static struct sln_region regions[3];static struct sfl_region profile[3]={{0,0},{0,0},{0,0}};
static struct srwf_source_tempo_segment segment={100,480000};static struct srwf_source_tempo tempo;
static unsigned calls,fail_at,mode;static uint32_t generation;
static void wr(uint8_t*p,unsigned x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}static void w32(uint8_t*p,uint32_t x){wr(p,x);wr(p+2,x>>16);}
static int enter(void*p){(void)p;return 1;}static void exit_(void*p){(void)p;}
static void assign(unsigned v,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key){uint8_t*r=records+54*v;srwf_native_alloc_observe(v);r[29]=1;wr(r+6,0x7fff);wr(r+16,owner);wr(r+24,vab);wr(r+20,program);wr(r+14,key);dirty[v]=0x3f;kon[0]|=(uint8_t)(1u<<v);}
static int32_t on(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t vel,uint16_t pan){unsigned v=calls++;(void)p;assert(vel==127&&pan==64);assert(v<23);if(fail_at==calls&&mode==1)return -1;assign(v,owner,vab,program,key);if(fail_at==calls&&mode==2)wr(records+54*v+30,1);if(fail_at==calls&&mode==3){assign(v+1,owner,vab,program,key);return (int32_t)(3u<<v);}return (int32_t)(1u<<v);}
static int values(void*p,const struct sfl_event*e,struct svs_values*v){(void)p;*v=(struct svs_values){(uint16_t)(100+e->region),200,e->pitch,0x27ff,0xcfaa};return 0;}static int control(void*p,const struct sfl_event*e){(void)p;(void)e;return 0;}
static void setup(unsigned layers,int second_group){struct sov_masks masks;struct snv_api api={0,enter,exit_,on};struct sln_values val={0,values,control};struct slc_io io;struct sfl_stream stream;unsigned i,ch,n=layers+(second_group?1:0),pos=28;
 memset(records,0,sizeof records);memset(shadow,0,sizeof shadow);memset(dirty,0,sizeof dirty);memset(kon,0,4);memset(kof,0,4);memset(ctx,0,sizeof ctx);memset(wire,0,sizeof wire);memset(groups,0,sizeof groups);calls=fail_at=mode=0;
 svl_init(&lease);assert(!svl_session(&lease,1));assert(!svs_init(&shadow_adapter,records,sizeof records,shadow,sizeof shadow,dirty,24));assert(!svs_generation(&shadow_adapter,1));assert(!sov_masks_init(&masks,kon,4,kof,4));ctx[38]=1;snv_observer_bind(&lease);assert(!snv_init(&native,&lease,&shadow_adapter,masks,api,ctx,1,2,1));
 for(i=0;i<3;i++){regions[i].source_program=regions[i].sample=regions[i].key_low=0;regions[i].key_high=127;for(ch=0;ch<16;ch++)regions[i].native_program[ch]=(int16_t)(4+i);}
 memcpy(wire,"SFSC",4);w32(wire+4,2);w32(wire+8,480);w32(wire+12,UINT32_MAX);w32(wire+16,100);w32(wire+20,n);
 for(i=0;i<n;i++){wire[pos++]=0;wire[pos++]=16;wire[pos++]=60;wire[pos++]=100;wire[pos++]=0;wire[pos++]=0;wr(wire+pos,4096+i);pos+=2;wr(wire+pos,i);pos+=2;wire[pos++]=(uint8_t)(second_group&&i==layers?10:4);}
 w32(wire+24,pos-28);groups[0]=(uint8_t)layers;if(second_group)groups[layers]=1;
 assert(!sfl_open(&stream,wire,pos,1,1,profile,3));assert(!srwf_source_tempo_init(&tempo,&segment,1,480,0,0,25600));sln_init(&layer);slc_init(&clock_);assert(!lsp_init(&policy,&layer,&io));assert(!slc_start_grouped(&clock_,&stream,0,groups,n,0,0,&tempo,0,0,io,&generation));assert(!sln_bind(&layer,&native,regions,3,val,generation));}
static unsigned live(void){unsigned i,n=0;for(i=0;i<24;i++)n+=layer.notes[i].live!=0;return n;}
int main(void){unsigned layers;uint8_t foreign_record[54],foreign_shadow[16];
 for(layers=2;layers<=3;layers++){setup(layers,0);assert(!lsp_step(&policy,&clock_,generation,100,0));assert(calls==layers&&live()==layers&&!policy.failure);assert(!lsp_step(&policy,&clock_,generation,100,0));assert(!live()&&(kof[0]&((1u<<layers)-1))==((1u<<layers)-1));}
 /* Same-key second logical group released by first deadline, timer retained. */
 setup(2,1);assert(!lsp_step(&policy,&clock_,generation,100,0));assert(live()==3);assert(!lsp_step(&policy,&clock_,generation,100,0));assert(!live()&&clock_.gates[1].active&&clock_.gates[1].released&&(kof[0]&7)==7);
 /* Stolen middle child never gets touched by grouped OFF. */
 setup(3,0);assert(!lsp_step(&policy,&clock_,generation,100,0));assign(1,33,0,7,42);memcpy(foreign_record,records+54,54);memcpy(foreign_shadow,shadow+16,16);assert(!lsp_step(&policy,&clock_,generation,100,0));assert(!memcmp(foreign_record,records+54,54)&&!memcmp(foreign_shadow,shadow+16,16));assert(!(kof[0]&2)&&layer.stolen==1&&!policy.failure);
 /* Second child exhaustion stops only this generation; first known child off. */
 setup(3,0);mode=1;fail_at=2;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(policy.failure==LSP_EXHAUSTED&&policy.failed_id==2&&policy.cancels==1);assert(!clock_.running&&!live()&&!layer.bound&&!native.fault&&!layer.unresolved&&layer.dropped==1);assert(kof[0]==1&&kon[0]==0&&calls==2);
 /* Post-claim apply conflict: keep failed known token and unresolved latch. */
 setup(3,0);mode=2;fail_at=2;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(policy.failure==LSP_UNRESOLVED&&layer.unresolved&&layer.bound&&native.fault);assert(!native.valid[0]&&native.valid[1]&&live()==1&&kof[0]==1&&(kon[0]&2));wr(records+54+30,0);sln_cancel(&layer,generation);assert(!live()&&!native.valid[1]&&layer.unresolved&&layer.bound);assert(sln_bind(&layer,&native,regions,3,(struct sln_values){0,values,control},generation+1)==-1);
 /* Unknown multi-mask on child2: known child1 canceled, unclaimed2/3 untouched. */
 setup(3,0);mode=3;fail_at=2;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(policy.failure==LSP_UNRESOLVED&&native.fault&&layer.unresolved&&layer.bound&&!live());assert(kof[0]==1&&(kon[0]&6)==6&&records[54+29]==1&&records[108+29]==1);
 /* Stale generation cannot stop/reopen another clock. */
 assert(lsp_step(&policy,&clock_,generation+1,100,0)==SLC_STALE);
 /* Counter limit rejects before native call; MAX-1 exhaustion is detected. */
 setup(2,0);layer.dropped=UINT32_MAX;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(policy.failure==LSP_COUNTER_LIMIT&&!calls&&policy.cancels==1&&!policy.cancel_blocked);
 setup(2,0);layer.dropped=UINT32_MAX-1;mode=1;fail_at=1;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(policy.failure==LSP_EXHAUSTED&&layer.dropped==UINT32_MAX&&calls==1);
 /* Check the complete callback tuple, not just on/context/cancel. */
 setup(2,0);{struct slc_io saved=clock_.io;clock_.io.off=0;assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_INVALID&&!calls);clock_.io=saved;clock_.io.control=0;assert(lsp_stop(&policy,&clock_,generation)==SLC_INVALID&&!calls);clock_.io=saved;}
 /* Nonloop end can set running0 during a failed OFF: still cancel unretired. */
 setup(2,0);assert(!lsp_step(&policy,&clock_,generation,100,0));wr(records+54+30,1);assert(lsp_step(&policy,&clock_,generation,100,0)==SLC_CALLBACK);assert(!clock_.running&&clock_.retired&&policy.cancels==1&&policy.cancel_blocked&&policy.remaining_known==1&&layer.bound&&native.valid[1]);assert(policy.failure==LSP_OFF_FAILED&&!policy.cancel_unresolved);
 /* Explicit stop exposes known-token retirement failure, not a false OK. */
 setup(2,0);assert(!lsp_step(&policy,&clock_,generation,100,0));wr(records+30,1);assert(lsp_stop(&policy,&clock_,generation)==SLC_CALLBACK);assert(policy.cancel_blocked&&policy.remaining_known==1&&layer.bound&&native.valid[0]);
 puts("strict layer policy PASS: 2/3 layers, source same-key group-off, stolen child untouched, exhaustion generation-stop, known partial cancel and unknown-effect latch; original drivers unchanged");return 0;}
