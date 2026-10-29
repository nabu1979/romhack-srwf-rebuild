#include <stdint.h>
#include <stdlib.h>
static unsigned fixture_case,fixture_size;
static uint32_t fixture_now;
static unsigned make_stream(uint8_t*,unsigned);
#include "generated/common_fixture.c"

/* All streams below are authored synthetic fixtures, not music assets. */
static void u32(uint8_t*p,uint32_t n){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(n>>(i*8));}
static unsigned make_stream(uint8_t*b,unsigned kind){
 unsigned n=28,count=0,i;memset(b,0,512);memcpy(b,"SFSC",4);u32(b+4,2);u32(b+8,480);
 u32(b+12,kind==3?UINT32_MAX:0);u32(b+16,kind==1?1000:32);
 if(kind==1){for(i=0;i<24;i++){
  const uint8_t e[]={0,0x10,60,100,0,0,0,16,1,0,127};
  memcpy(b+n,e,sizeof e);n+=sizeof e;count++;
 }}else{
  const uint8_t events[]={
   0,0x10,60,100,0,0,0,16,0,0,5,
   1,0x20,1,127, 1,0x20,7,83, 1,0x20,11,71, 1,0x20,10,31,
   1,0x40,90,0, 1,0x30,0,
   1,0x10,60,95,0,0,0,16,1,0,4,
   1,0x20,1,0, 1,0x20,10,95,
   1,0x10,60,100,0,0,0,16,0,0,2,
   1,0x20,11,127};
  memcpy(b+n,events,sizeof events);n+=sizeof events;count=12;
 }
 u32(b+20,count);u32(b+24,n-28);return n;
}
static uint64_t hash(uint64_t h,const void*p,unsigned n){const uint8_t*b=p;while(n--)h=(h^*b++)*UINT64_C(1099511628211);return h;}
static uint64_t snapshot(void){uint64_t h=UINT64_C(1469598103934665603);
 h=hash(h,&player2,sizeof player2);h=hash(h,&pool,sizeof pool);h=hash(h,&native,sizeof native);
 h=hash(h,&lease,sizeof lease);h=hash(h,&shadow_adapter,sizeof shadow_adapter);
 h=hash(h,records,sizeof records);h=hash(h,shadow,sizeof shadow);h=hash(h,dirty,sizeof dirty);
 h=hash(h,kon,sizeof kon);h=hash(h,kof,sizeof kof);return hash(h,ctx,sizeof ctx);
}
int real_sln_on(void*,uint32_t,uint32_t,const struct sfl_event*);
void real_sln_off(void*,uint32_t,uint32_t);
int real_sln_control(void*,uint32_t,const struct sfl_event*);
void real_sln_cancel(void*,uint32_t);
static unsigned log_events,evaluations,allocated_values,preflights,retirements;
static const struct sln_calculated_values*original_calculators;
static int cp(void*c,const struct sfl_event*e,uint32_t id){preflights++;return original_calculators->preflight(c,e,id);}
static int ca(void*c,const struct sfl_event*e,uint32_t id,struct svl_token t,struct svs_values*v){allocated_values++;return original_calculators->allocated(c,e,id,t,v);}
static int cv(void*c,const struct sfl_event*e,uint32_t id,unsigned w,struct svs_values*v){evaluations++;return original_calculators->current(c,e,id,w,v);}
static int cr(void*c,uint32_t id){retirements++;return original_calculators->retire(c,id);}
static const struct sln_calculated_values counted={cp,ca,cv,cr};
int sln_on(void*c,uint32_t g,uint32_t id,const struct sfl_event*e){int r=real_sln_on(c,g,id,e);
 if(log_events)printf("E on %u %u %u %u %u %u %u %u %d\n",g,id,e->tick,e->duration,e->region,e->key,e->velocity,player2.bridge.at_sample,r);
 return r;
}
void sln_off(void*c,uint32_t g,uint32_t id){if(log_events)printf("E off %u %u %u\n",g,id,player2.bridge.at_sample);real_sln_off(c,g,id);}
int sln_control(void*c,uint32_t g,const struct sfl_event*e){int r=real_sln_control(c,g,e);
 if(log_events)printf("E control %u %u %u %u %u %u %u %d\n",g,e->tick,e->kind,e->controller,e->value,e->program,player2.bridge.at_sample,r);
 /* Model another native owner between source steps, after a control finished.
  * Same native tuple with a changed allocation epoch must still be reaped. */
 if(fixture_case==2&&e->kind==SFL_CONTROLLER&&e->controller==7)srwf_native_alloc_observe(0);
 return r;
}
void sln_cancel(void*c,uint32_t g){if(log_events)printf("E cancel %u\n",g);real_sln_cancel(c,g);}
static int32_t callback_on(void*c,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 uint32_t g=player2.base.selected.generation;
 assert(lp2_callback(&player2,g,9,100,now2)==LP_BUSY);
 assert(lp2_pause(&player2,g,1)==LP_BUSY);assert(lp2_stop(&player2,g,now2)==LP_BUSY);
 assert(lp2_refresh(&player2,g,now2)==LP_BUSY);assert(lp2_step(&player2,g,100,now2)==LP_BUSY);
 voice=calls%24;return on2(c,owner,vab,program,key,velocity,pan);
}
static int advance(int batched,uint32_t g,unsigned n,unsigned budget){unsigned i;int r=0;
 if(batched)return lp2_callback(&player2,g,n,budget,now2);
 for(i=0;i<n&&!r;i++)r=lp2_step(&player2,g,budget,now2);return r;
}
int main(int argc,char**argv){uint32_t g;unsigned frame,n,case_id,batched;int r;uint64_t before;
 assert(argc==4);load_tables(argv[1]);case_id=(unsigned)atoi(argv[2]);batched=(unsigned)atoi(argv[3]);
 fixture_case=case_id==1?1:case_id==2?2:case_id==3?3:0;
 fixture_now=case_id==4?0xfffffff0u:1000;fixture2();g=go2(0);
 original_calculators=player2.base.layer.calculated;player2.base.layer.calculated=&counted;
 native.api.keyon=callback_on;log_events=1;
 /* Atomic invalid batch length, stale generation, pause, and backward clock. */
 before=snapshot();assert(lp2_callback(&player2,g,0,100,now2)==LP_INVALID);
 assert(lp2_callback(&player2,g,10,100,now2)==LP_INVALID);
 assert(lp2_callback(&player2,g+1,9,100,now2)==LP_STALE);assert(snapshot()==before);
 assert(!lp2_pause(&player2,g,1));before=snapshot();
 assert(!lp2_callback(&player2,g,9,100,now2+100)&&snapshot()==before);
 assert(!lp2_pause(&player2,g,0));before=snapshot();
 assert(lp2_callback(&player2,g,9,100,now2-1)==LP_INVALID&&snapshot()==before);
 if(case_id==5)mode=1;if(case_id==6)mode=2;
 for(frame=0;frame<16;frame++){
  unsigned old_evaluations=evaluations;
  n=case_id==7?1:case_id==8?8:case_id==9?9:(frame&1?9:8);
  /* Same sample time in TWO separate callbacks must not suppress the second
   * callback's full refresh; later callbacks advance and include uint32 wrap. */
  if(frame!=1)now2+=735;
  r=advance((int)batched,g,n,case_id==10?0:100);
  if(case_id==1&&frame==1)assert(evaluations>old_evaluations);
  printf("S %u %u %u %d %016llx\n",frame,n,now2,r,(unsigned long long)snapshot());
  if(r)break;
 }
 if(case_id==5||case_id==6||case_id==10)assert(r==LP_FAILED);else assert(!r);
 if(case_id==3)assert(!player2.base.clock.running&&player2.base.clock.ended);
 if(case_id==11){fail_close2=1;assert(lp2_stop(&player2,g,++now2)==LP_FAILED);fail_close2=0;}
 r=lp2_stop(&player2,g,++now2);
 printf("T %d %016llx\n",r,(unsigned long long)snapshot());
 if(case_id==2||case_id==6){assert(r==LP_FAILED&&player2.base.selected.pinned);}
 else{assert(!player2.base.selected.pinned);assert(lp2_callback(&player2,g,9,100,now2)==LP_STALE);}
 if((case_id<5&&case_id!=2)||case_id==7||case_id==8||case_id==9){
  memset(&workspace2,0,sizeof workspace2);g=go2(1);assert(g==2);
  original_calculators=player2.base.layer.calculated;player2.base.layer.calculated=&counted;
  assert(!advance((int)batched,g,9,100));assert(!lp2_stop(&player2,g,++now2));
  printf("R %016llx\n",(unsigned long long)snapshot());
 }
 printf("COUNTS current=%u allocated=%u preflight=%u retired=%u onsets=%u\n",evaluations,allocated_values,preflights,retirements,calls);
 return 0;
}
