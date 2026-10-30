/* Host-only adversarial integration. Actual adapter + actual native ownership,
 * shadow, own-bit Stop and sln lifecycle C. Synthetic RAM and read callbacks;
 * not cycle-accurate SPU/emulator execution or an immutable sample certificate. */
#include "rr0_native_adapter.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct fixture {
 struct sln_adapter layer; struct snv_binding native; struct svl_context epochs;
 struct svs_adapter shadow; struct rra_adapter rr;
 uint8_t records[1296],shadows[384],dirty[24],kon[4],kof[4];
 uint32_t hw_pending,hw_off,endx,mode,base;uint16_t envx[24],spucnt; unsigned syncs,consume_at,irq,entries,exits;
 unsigned stop_calls,close_calls,close_mutation; int stop_result,close_result;
 struct rrn_stamp stamp;
};
static void wr16(uint8_t*p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void wr32(uint8_t*p,uint32_t v){wr16(p,(uint16_t)v);wr16(p+2,(uint16_t)(v>>16));}
static uint32_t rd32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static int enter(void*p){struct fixture*f=p;int prior=(int)f->irq;f->irq=0;f->entries++;return prior;}
static void exit_(void*p){struct fixture*f=p;assert(!f->irq);f->irq=1;f->exits++;}
static uint16_t read16(void*p,uint32_t address){
 struct fixture*f=p;assert(!f->irq);
 if(address==0x1f801d9cu||address==0x1f801d9eu){
  ++f->syncs;if(f->consume_at&&f->syncs>=f->consume_at)f->hw_pending=f->hw_off=0;
  return (uint16_t)(f->endx>>(address==0x1f801d9eu?16:0));
 }
 if(address==0x1f801daau)return f->spucnt;
 if(address>=0x1f801c0cu&&address<=0x1f801d7cu&&(address&15)==12)return f->envx[(address-0x1f801c0cu)/16];
 if(address==0x1f801d8cu||address==0x1f801d8eu)return (uint16_t)(f->hw_off>>(address==0x1f801d8eu?16:0));
 assert(address==0x1f801d88u||address==0x1f801d8au);
 return (uint16_t)(f->hw_pending>>(address==0x1f801d8au?16:0));
}
static uint32_t read32(void*p,uint32_t address){struct fixture*f=p;assert(!f->irq);assert(address==0x8012d0a8u||address==0x8012cfdcu);return address==0x8012d0a8u?f->mode:f->base;}
static struct rrn_stamp stamp_(void*p){struct fixture*f=p;assert(!f->irq);return f->stamp;}
static int stop_(void*p){struct fixture*f=p;assert(!f->irq);f->stop_calls++;return f->stop_result;}
static int close_(void*p){struct fixture*f=p;assert(!f->irq);f->close_calls++;if(f->close_mutation==1)f->base=0x1f801c10;if(f->close_mutation==2)f->spucnt=0x40;return f->close_result;}
static void setup(struct fixture*f){
 struct rra_io io;memset(f,0,sizeof *f);f->irq=1;f->base=0x1f801c00;f->consume_at=1;
 f->stamp.domain=1;f->stamp.qualified=1;f->stamp.source=RRN_TIMER2_CPU_MAX;f->stamp.count=100;
 svl_init(&f->epochs);assert(!svl_session(&f->epochs,1));
 assert(!svs_init(&f->shadow,f->records,sizeof f->records,f->shadows,sizeof f->shadows,f->dirty,sizeof f->dirty));assert(!svs_generation(&f->shadow,1));
 f->native.epochs=&f->epochs;f->native.shadow=&f->shadow;f->native.session=1;f->native.api.opaque=f;f->native.api.enter=enter;f->native.api.exit=exit_;
 assert(!sov_masks_init(&f->native.masks,f->kon,sizeof f->kon,f->kof,sizeof f->kof));
 sln_init(&f->layer);f->layer.native=&f->native;f->layer.bound=1;f->layer.generation=7;f->layer.retain_tails=1;
 io.context=f;io.read16=read16;io.read32=read32;io.stamp=stamp_;assert(!rra_init(&f->rr,&f->layer,io,11));
}
static void claim(struct fixture*f,unsigned v,uint32_t note){
 struct svl_batch batch={0};struct svs_values values={100,200,0x1000,0x0cff,0x5fc0};uint8_t voice=(uint8_t)v;uint8_t*r=f->records+54*v;
 r[29]=1;wr16(r+16,1);wr16(r+24,1);wr16(r+20,2);wr16(r+14,60);
 assert(!svl_observe(&f->epochs,v,SVL_ASSIGN));assert(!svs_claim(&f->shadow,1,v,note,1,1,2,60));assert(!svl_prepare(&f->epochs,&batch,note,&voice,1));assert(!svl_commit(&f->epochs,&batch));
 f->native.notes[v]=batch.tokens[0];f->native.valid[v]=1;f->layer.notes[v].id=note;f->layer.notes[v].live=1;f->layer.notes[v].event.key=60;
 assert(!svs_apply(&f->shadow,1,v,note,values));wr32(f->kon,rd32(f->kon)|(1u<<v));
}
static void add(struct fixture*f,unsigned v,uint32_t note){int cookie=enter(f);claim(f,v,note);assert(!rra_track_locked(&f->rr,note,0x1234,RRA_FASTEST_LINEAR_SHIFT0));if(cookie)exit_(f);
}
static void flush(struct fixture*f,int tap,uint32_t mask){
 rra_flush_enter(&f->rr);assert(!f->irq);if(tap){rra_capture_emit(&f->rr,0,rd32(f->kof));rra_capture_emit(&f->rr,1,mask);}
 /* Models the native emit exactly once, then native software queue clear. */
 f->hw_pending=mask;f->hw_off=rd32(f->kof);wr32(f->kon,0);wr32(f->kof,0);rra_flush_leave(&f->rr);assert(f->irq);
}
static void assert_live(struct fixture*f,unsigned v){assert(f->layer.notes[v].live&&f->native.valid[v]&&svl_owned(&f->epochs,f->native.notes[v]));assert(!rra_can_unpin(&f->rr));}
static void assert_released(struct fixture*f,unsigned v){assert(!f->layer.notes[v].live&&!f->native.valid[v]&&!f->shadow.leases[v].valid);assert(rd32(f->kof)&(1u<<v));assert(!(rd32(f->kon)&(1u<<v)));assert(!rra_can_unpin(&f->rr));}
static unsigned cases;
static void natural_all(void){unsigned v,before;for(v=0;v<24;v++)for(before=0;before<2;before++){
 struct fixture f;setup(&f);add(&f,v,101);if(before)rra_gate(&f.rr,7,101);assert_live(&f,v);flush(&f,1,1u<<v);assert(f.rr.consumed==1&&f.rr.slots[v].gate.phase==RRN_POST_FLUSH);assert_live(&f,v);
 if(!before)rra_gate(&f.rr,7,101);wr32(f.kon,1u<<((v+1)%24));wr32(f.kof,1u<<((v+1)%24));f.endx=1u<<v;f.stamp.count=6244;assert(!rra_service(&f.rr));assert_live(&f,v); /* delta6144 -1 =>7 */
 f.stamp.count=12389;assert(!rra_service(&f.rr));assert_released(&f,v);assert(f.rr.releases==1&&f.rr.forces==0);assert(rd32(f.kon)==(1u<<((v+1)%24)));assert(rd32(f.kof)==((1u<<((v+1)%24))|(1u<<v)));cases++;
}}
static void negative_emission(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<6;mode++){
 struct fixture f;setup(&f);add(&f,v,101);rra_gate(&f.rr,7,101);
 if(mode==2)f.mode=1;if(mode==3)f.base=0x1f801c10;if(mode==4)f.consume_at=0;
 flush(&f,mode!=0,mode==1?0:1u<<v);
 if(mode==5){/* valid immediate consumption, but no timer qualification */f.stamp.qualified=0;f.endx=1u<<v;f.stamp.count=6200;assert(!rra_service(&f.rr));assert_live(&f,v);}
 else {assert(f.rr.failed&&f.rr.slots[v].gate.phase==RRN_FAILED);if(mode==4)assert(f.rr.polls==RRA_POLL_LIMIT);assert_live(&f,v);}
 assert(!rra_force_off(&f.rr,7,101));assert_released(&f,v);cases++;
}}
static void stationary_forces(void){unsigned v,action;for(v=0;v<24;v++)for(action=0;action<5;action++){
 struct fixture f;setup(&f);add(&f,v,101);rra_gate(&f.rr,7,101);flush(&f,1,1u<<v);f.endx=1u<<v;assert(!rra_service(&f.rr));assert_live(&f,v);
 if(action==0)assert(!rra_force_off(&f.rr,7,101));else if(action==1)assert(!rra_pause(&f.rr,7));else if(action==2)assert(!rra_cancel(&f.rr,7));else if(action==3)assert(!rra_stop(&f.rr,7,stop_,&f));else {assert(rra_close(&f.rr,7,stop_,close_,&f)==1);assert(!f.close_calls&&!rra_can_unpin(&f.rr));flush(&f,1,0);assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);assert(rra_close(&f.rr,7,stop_,close_,&f)==1);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending);assert(!rra_close(&f.rr,7,stop_,close_,&f));}
 if(action==4)assert(rra_can_unpin(&f.rr)&&f.close_calls==1);else assert_released(&f,v);cases++;
}}
static void failures(void){unsigned v;for(v=0;v<24;v++){
 struct fixture f;setup(&f);add(&f,v,101);wr16(f.records+54*v+30,1);assert(rra_close(&f.rr,7,stop_,close_,&f)==-1);assert_live(&f,v);assert(!f.stop_calls&&!f.close_calls);assert(f.layer.fault&&f.rr.failed);wr16(f.records+54*v+30,0);assert(rra_close(&f.rr,7,stop_,close_,&f)==1);flush(&f,1,0);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(rra_can_unpin(&f.rr));cases++;
 setup(&f);add(&f,v,101);f.stop_result=-1;assert(rra_close(&f.rr,7,stop_,close_,&f)==-1);assert(!f.close_calls&&!rra_can_unpin(&f.rr));f.stop_result=0;f.close_result=-1;assert(rra_close(&f.rr,7,stop_,close_,&f)==1);assert(!f.close_calls&&!rra_can_unpin(&f.rr));flush(&f,1,0);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(rra_close(&f.rr,7,stop_,close_,&f)==-1);assert(f.close_calls==1&&!rra_can_unpin(&f.rr));f.close_result=0;assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(rra_can_unpin(&f.rr));cases++;
}}
static void stale_and_foreign(void){unsigned v;for(v=0;v<24;v++){
 struct fixture f;uint8_t rec[1296],shadow[384],dirty[24],on[4],off[4];setup(&f);add(&f,v,101);assert(!svl_observe(&f.epochs,v,SVL_ASSIGN));
 memcpy(rec,f.records,sizeof rec);memcpy(shadow,f.shadows,sizeof shadow);memcpy(dirty,f.dirty,sizeof dirty);memcpy(on,f.kon,4);memcpy(off,f.kof,4);
 assert(!rra_force_off(&f.rr,7,101));assert(!memcmp(rec,f.records,sizeof rec)&&!memcmp(shadow,f.shadows,sizeof shadow)&&!memcmp(dirty,f.dirty,sizeof dirty)&&!memcmp(on,f.kon,4)&&!memcmp(off,f.kof,4));assert(!f.rr.slots[v].tracked&&!rra_can_unpin(&f.rr));cases++;
 setup(&f);add(&f,v,101);f.rr.bank_generation=12;rra_gate(&f.rr,7,101);assert(!f.rr.slots[v].tracked&&f.layer.notes[v].live);assert(!rra_can_unpin(&f.rr));cases++;
}}
static void overlaps(void){unsigned v;for(v=0;v<23;v++){
 struct fixture f;setup(&f);add(&f,v,101);add(&f,v+1,102);rra_gate(&f.rr,7,101);flush(&f,1,(1u<<v)|(1u<<(v+1)));f.stamp.count=6245;f.endx=(1u<<v)|(1u<<(v+1));assert(!rra_service(&f.rr));assert_released(&f,v);assert_live(&f,v+1);rra_gate(&f.rr,7,102);assert(!rra_service(&f.rr));assert_released(&f,v+1);cases++;
}}

static void reentrant(void){unsigned v;for(v=0;v<24;v++){
 struct fixture f;setup(&f);add(&f,v,101);rra_flush_enter(&f.rr);rra_flush_enter(&f.rr);assert(!f.irq&&f.rr.depth==2);
 rra_capture_emit(&f.rr,0,0);rra_capture_emit(&f.rr,1,1u<<v);wr32(f.kon,0);rra_flush_leave(&f.rr);assert(!f.irq&&f.rr.depth==1&&f.rr.active);rra_flush_leave(&f.rr);assert(f.irq&&!f.rr.active&&f.rr.failed&&!f.rr.consumed);assert_live(&f,v);assert(!rra_force_off(&f.rr,7,101));assert_released(&f,v);cases++;
}}
static void force_quiet_guards(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<5;mode++){
 struct fixture f;setup(&f);add(&f,v,101);assert(!rra_force_off(&f.rr,7,101));assert_released(&f,v);if(mode==0)wr32(f.kof,0);flush(&f,1,0);
 if(mode==0){assert(!f.rr.slots[v].koff_consumed);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);assert(rra_close(&f.rr,7,stop_,close_,&f)==1);}
 if(mode==1){f.envx[v]=1;f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);f.envx[v]=0;assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending);}
 if(mode==2){f.spucnt=0x40;f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);f.spucnt=0;assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending);f.spucnt=0x40;assert(rra_close(&f.rr,7,stop_,close_,&f)==-1);assert(!f.close_calls&&!rra_can_unpin(&f.rr));}
 if(mode==3){assert(!svl_observe(&f.epochs,v,SVL_ASSIGN));f.stamp.count+=6145;assert(rra_service(&f.rr)==-1);assert(f.rr.slots[v].force_pending);assert(rra_close(&f.rr,7,stop_,close_,&f)==1);}
 if(mode==4){f.stamp.domain=2;f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending);}
 assert(!f.close_calls&&!rra_can_unpin(&f.rr));cases++;
}}
static void unknown_force(void){unsigned v;for(v=0;v<24;v++){
 struct fixture f;setup(&f);add(&f,v,101);f.rr.slots[v].tracked=0;
 assert(!rra_pause(&f.rr,7));assert(!f.rr.unknown_force&&f.rr.slots[v].force_pending);
 assert(rra_close(&f.rr,7,stop_,close_,&f)==1);flush(&f,1,0);f.stamp.count+=6145;
 assert(!rra_service(&f.rr));assert(rra_bank_ready(&f.rr));assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(rra_can_unpin(&f.rr));cases++;
}}
static void supersession(void){unsigned v;for(v=0;v<24;v++){
 struct fixture f;int cookie;setup(&f);cookie=enter(&f);claim(&f,v,101);assert(!rra_commit_owned_locked(&f.rr,101));if(cookie)exit_(&f);
 assert(!rra_force_off(&f.rr,7,101));assert(f.rr.slots[v].force_pending);
 cookie=enter(&f);claim(&f,v,102);assert(!rra_commit_owned_locked(&f.rr,102));if(cookie)exit_(&f);
 assert(!f.rr.slots[v].force_pending&&!f.rr.unknown_force&&f.rr.dirty_mask==(1u<<v));assert(!rra_bank_ready(&f.rr));
 assert(!rra_force_off(&f.rr,7,102));flush(&f,1,0);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(rra_bank_ready(&f.rr));cases++;
}}
static void admission(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<10;mode++){
 struct fixture f;uint8_t rec[1296],shadow[384],dirty[24],on[4],off[4];int cookie;uint32_t certificate=0x1234;unsigned policy=RRA_FASTEST_LINEAR_SHIFT0;
 setup(&f);cookie=enter(&f);claim(&f,v,101);
 if(mode==0)wr16(f.shadows+16*v+8,0x27ff);if(mode==1)wr16(f.shadows+16*v+10,0x5fc1);if(mode==2)wr32(f.kon,0);if(mode==3)wr32(f.kof,1u<<v);if(mode==4)certificate=0;if(mode==5)policy=0;
 if(mode==6)assert(!rra_track_locked(&f.rr,101,certificate,policy));if(mode==7)f.native.valid[v]=0;if(mode==8)assert(!svl_observe(&f.epochs,v,SVL_ASSIGN));if(mode==9)f.rr.bank_generation=0;
 memcpy(rec,f.records,sizeof rec);memcpy(shadow,f.shadows,sizeof shadow);memcpy(dirty,f.dirty,sizeof dirty);memcpy(on,f.kon,4);memcpy(off,f.kof,4);
 assert(rra_track_locked(&f.rr,101,certificate,policy)==-1);assert(!memcmp(rec,f.records,sizeof rec)&&!memcmp(shadow,f.shadows,sizeof shadow)&&!memcmp(dirty,f.dirty,sizeof dirty)&&!memcmp(on,f.kon,4)&&!memcmp(off,f.kof,4));if(cookie)exit_(&f);assert(!rra_can_unpin(&f.rr));cases++;
}}


static void later_close_guards(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<4;mode++){
 struct fixture f;setup(&f);add(&f,v,101);
 if(mode<2){f.rr.slots[v].tracked=0;if(!mode)assert(!rra_force_off(&f.rr,7,101));else rra_gate(&f.rr,7,101);assert(!f.rr.unknown_force&&f.rr.slots[v].force_pending);assert(!rra_cancel(&f.rr,7));flush(&f,1,0);f.stamp.count+=6145;assert(!rra_service(&f.rr));assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(f.close_calls==1&&rra_can_unpin(&f.rr));}
 else{rra_gate(&f.rr,7,101);flush(&f,1,1u<<v);f.endx=1u<<v;f.stamp.count+=6145;assert(!rra_service(&f.rr));assert_released(&f,v);f.close_mutation=mode-1;assert(rra_close(&f.rr,7,stop_,close_,&f)==-1);assert(f.close_calls==1&&!rra_can_unpin(&f.rr));}
 cases++;
}}
static void simultaneous(void){unsigned v,mode;for(mode=0;mode<2;mode++){
 struct fixture f;setup(&f);for(v=0;v<24;v++)add(&f,v,101+v);
 if(!mode){assert(!rra_pause(&f.rr,7));for(v=0;v<24;v++)assert(f.rr.slots[v].force_pending);assert(rd32(f.kof)==0xffffff);assert(rra_close(&f.rr,7,stop_,close_,&f)==1);flush(&f,1,0);for(v=0;v<24;v++)assert(f.rr.slots[v].koff_consumed);f.stamp.count+=6145;assert(!rra_service(&f.rr));for(v=0;v<24;v++)assert(!f.rr.slots[v].force_pending);assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(rra_can_unpin(&f.rr));}
 else{for(v=0;v<24;v++)rra_gate(&f.rr,7,101+v);flush(&f,1,0xffffff);assert(f.rr.consumed==24);f.stamp.count+=6145;f.endx=0xffffff;assert(!rra_service(&f.rr));assert(f.rr.releases==24&&rd32(f.kof)==0xffffff);assert(!rra_close(&f.rr,7,stop_,close_,&f));assert(rra_can_unpin(&f.rr));}
 cases++;
}}

static void release_bookkeeping(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<5;mode++){
 struct fixture f;uint8_t records[1296];setup(&f);add(&f,v,101);wr16(f.records+54*v+6,0x7fff);
 assert(!rra_force_off(&f.rr,7,101));
 if(mode==0)wr16(f.records+54*v+2,0xabcd);
 if(mode==1)wr16(f.records+54*v+6,0);
 if(mode==2)wr16(f.records+54*v+6,0x1234);
 if(mode==3)wr16(f.records+54*v+16,2);
 if(mode==4)f.records[54*v+29]=1;
 memcpy(records,f.records,sizeof records);flush(&f,1,0);f.stamp.count+=6145;
 if(mode<2){assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending);assert(!srt_owned_locked(&f.epochs,&f.shadow,f.native.masks,&f.rr.slots[v].released));assert(!rra_bank_ready(&f.rr)||!f.rr.dirty_mask);}
 else{(void)rra_service(&f.rr);assert(f.rr.slots[v].force_pending);assert(!rra_bank_ready(&f.rr));}
 assert(!memcmp(records,f.records,sizeof records));cases++;
}}

int main(void){unsigned v,mode;for(v=0;v<24;v++)for(mode=0;mode<2;mode++){
 struct fixture f;setup(&f);add(&f,v,101);wr16(f.records+54*v+6,0x7fff);f.envx[v]=0x7fff;
 assert(!rra_force_off(&f.rr,7,101));if(mode)wr16(f.records+54*v+6,0x7000);flush(&f,1,0);
 f.stamp.count+=6145;f.envx[v]=0x1234;wr16(f.records+54*v+6,0x1234);
 if(!mode){assert(f.rr.slots[v].koff_consumed);assert(rra_service(&f.rr)==-1&&f.rr.failed&&f.rr.errors==1);}
 else{assert(!f.rr.slots[v].koff_consumed);assert(!rra_service(&f.rr));}
 assert(f.rr.slots[v].force_pending&&!rra_bank_ready(&f.rr));cases++;
 }printf("{\"status\":\"FROZEN_ENVX_DEFECT_REPRODUCED\",\"cases\":%u,\"consumed_then_false_fault\":24,\"first_flush_positive_change_never_baselines\":24}\n",cases);return 0;}
