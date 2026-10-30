#include "rr0_resident_glue.h"
#include "rr0_native_wrappers.h"
#include "record9_capability.h"
#if !defined(SRWF_RR0_DIAGNOSTIC) || SRWF_RR0_DIAGNOSTIC != 1
#error Explicit_RR0_diagnostic_build_only
#endif
#ifndef SRWF_RR0_RUN_ID
#error External_single_cold_launch_run_id_required
#endif
static struct rra_adapter rrd_sidecar;
static struct rqd_domain rrd_domain;
static struct rrd_status rrd_diagnostics;
static uint32_t foreign_pending;
static uint64_t foreign_epoch[24];
extern int f_native_enter(void);
extern void f_native_leave(void);
extern void f_native_vab_close(int);
static void count(uint32_t*p){if(*p!=UINT32_MAX)++*p;}
static uint16_t read16(void*c,uint32_t a){(void)c;return *(volatile uint16_t*)(uintptr_t)a;}
static uint32_t read32(void*c,uint32_t a){(void)c;return *(volatile uint32_t*)(uintptr_t)a;}
static struct rrn_stamp stamp(void*c){struct rqd_io io={0,read16,read32};(void)c;return rqd_stamp(&rrd_domain,io);}
static int global_enter(void*c){(void)c;return f_native_enter();}
static void global_leave(void*c){(void)c;f_native_leave();}
static void global_close(void*c,int b){(void)c;f_native_vab_close(b);}
static struct rrn_stamp generation_stamp(void*c){
 struct rrn_stamp invalid={0,0,0,RRN_TIMER2_CPU_MAX};(void)c;
 if(!rrd_domain.attempted){
  const struct rqd_launch launch={RQD_ORIGINAL_SHA256,RQD_BIOS_SHA256,RQD_CORE_REVISION,SRWF_RR0_RUN_ID,RQD_REQUIRED_FLAGS,100,8};
  /* First real loaded-bank Close is after sound setup. Before setup is
   * observable, no continuity is invented and pending allocation stays held. */
  if(!(read16(0,0x1f801daau)&0x8000u)||read32(0,0x8012cfdcu)!=0x1f801c00u||(read32(0,0x8012d0a8u)&1u))return invalid;
  if(rqd_begin(&rrd_domain,&launch))return invalid;
 }
 return stamp(0);
}
int rrd_lifetime_init(const struct svl_context*e){
 struct rbg_io x={0,read16,read32,generation_stamp,global_enter,global_leave,global_close};return rbg_bind(e,x);
}
static int enter(void){return rrd_sidecar.layer->native->api.enter(rrd_sidecar.layer->native->api.opaque);}
static void leave(int x){if(x==1)rrd_sidecar.layer->native->api.exit(rrd_sidecar.layer->native->api.opaque);}
int rrd_is_layer(const struct sln_adapter*l){return rrd_diagnostics.bound&&rrd_sidecar.layer==l&&rrd_sidecar.pinned;}
int rrd_held(void){return rrd_diagnostics.bound&&rrd_sidecar.pinned;}
int rrd_bind(struct sln_adapter*l,unsigned record,uint32_t generation){
 struct rra_io io={0,read16,read32,stamp};int cookie;
 if(record!=9)return 0;
 if(!l||!l->native||!generation||rrd_held())return -1;
 if(rra_wrapper_bind(0))return -1;
 cookie=l->native->api.enter(l->native->api.opaque);
 if(!rrd_domain.attempted){
  const struct rqd_launch launch={RQD_ORIGINAL_SHA256,RQD_BIOS_SHA256,RQD_CORE_REVISION,SRWF_RR0_RUN_ID,RQD_REQUIRED_FLAGS,100,8};
  if(rqd_begin(&rrd_domain,&launch)){if(cookie==1)l->native->api.exit(l->native->api.opaque);return -1;}
 }
 if(!rrd_domain.active||rra_init(&rrd_sidecar,l,io,generation)||rra_wrapper_bind(&rrd_sidecar)){if(cookie==1)l->native->api.exit(l->native->api.opaque);return -1;}
 rrd_diagnostics.bound=1;rrd_diagnostics.record=record;rrd_diagnostics.generation=generation;rrd_diagnostics.session=l->native->session;rrd_diagnostics.bank=l->native->vab;rrd_diagnostics.native_generation=rbg_status()->generation[rrd_diagnostics.bank];
 rrd_diagnostics.bank_address=read32(0,0x80151308u+4*rrd_diagnostics.bank);rrd_diagnostics.bank_header=read32(0,0x801511e8u+4*rrd_diagnostics.bank);
 rrd_diagnostics.stop_requested=0;
 rrd_diagnostics.seq_closed=rrd_diagnostics.vab_deferred=rrd_diagnostics.vab_closed=rrd_diagnostics.fault=0;
 if(foreign_pending||rbg_poisoned(rrd_diagnostics.bank)||*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)!=1||!rrd_diagnostics.bank_address||!stamp(0).qualified){rrd_diagnostics.fault=1;rrd_sidecar.unknown_force=1;if(cookie==1)l->native->api.exit(l->native->api.opaque);return -1;}
 if(cookie==1)l->native->api.exit(l->native->api.opaque);
 return 0;
}
int rrd_note_committed(struct sln_adapter*l,uint32_t generation,uint32_t note,const struct sfl_event*e){
 unsigned i,v;int cookie,rc=0;struct snv_binding*n;
 if(!rrd_is_layer(l))return 0;
 if(generation!=rrd_diagnostics.generation||!e||rrd_diagnostics.seq_closed||rrd_diagnostics.fault)return -1;
 cookie=enter();n=l->native;
 if(rra_commit_owned_locked(&rrd_sidecar,note))rc=-1;
 for(i=0;!rc&&i<2;i++)if(e->region==rra_record9_regions[i].region){
  const struct rra_record9_region*r=&rra_record9_regions[i];
  for(v=0;v<24;v++)if(n->valid[v]&&n->notes[v].note==note)break;
  if(v==24||e->sample!=r->sample||e->key!=r->key||read16(0,(uint32_t)(uintptr_t)(n->shadow->shadow+16*v+4))!=r->pitch||rra_track_locked(&rrd_sidecar,note,r->certificate,RRA_FASTEST_LINEAR_SHIFT0))rc=-1;
 }
 if(rc){rrd_sidecar.unknown_force=1;rrd_diagnostics.fault=1;}
 leave(cookie);return rc;
}
void rrd_musical_off(struct sln_adapter*l,uint32_t g,uint32_t note){if(rrd_is_layer(l))rra_gate(&rrd_sidecar,g,note);else sln_off(l,g,note);}
void rrd_cancel(struct sln_adapter*l,uint32_t g){if(rrd_is_layer(l)){if(rra_cancel(&rrd_sidecar,g))rrd_diagnostics.fault=1;}else sln_cancel(l,g);}
int rrd_pause(struct sln_adapter*l,uint32_t g){return rrd_is_layer(l)?rra_pause(&rrd_sidecar,g):0;}
int rrd_seq_close_checked(int owner,int vab,uint8_t*context){
 unsigned i,tracks;int cookie,ok=1;
 if(!rrd_held())return 0;
 cookie=enter();
 if(owner!=(int)rrd_sidecar.layer->native->owner||vab!=(int)rrd_diagnostics.bank||context!=rrd_sidecar.layer->native->seq_context||(*(volatile uint32_t*)0x801501f0u&(1u<<(unsigned)owner)))ok=0;
 tracks=*(volatile uint16_t*)0x80150a7au;
 if(tracks>16)ok=0;
 for(i=0;ok&&i<tracks;i++)if(*(volatile uint32_t*)(context+176*i+0x98)||context[176*i+0x22]!=0xff)ok=0;
 if(ok)rrd_diagnostics.seq_closed=1;else{rrd_diagnostics.fault=1;rrd_sidecar.unknown_force=1;}
 leave(cookie);return ok?0:-1;
}
/* The native sequence Close only resets software. Sample allocation is retained
 * by THIS actual VAB-close guard, including original immediate Stop→Close→free.
 * No unknown owner/VAB or explicit failed held lifetime is ever freed here.
 */
void rrd_vab_close(int vab){
 int cookie=f_native_enter();
 if(!rrd_held()||vab!=(int)rrd_diagnostics.bank){
  int known=vab==(int)rrd_diagnostics.bank&&rbg_status()->generation[rrd_diagnostics.bank]==rrd_diagnostics.native_generation&&rrd_diagnostics.bank_address&&read32(0,0x80151308u+4*rrd_diagnostics.bank)==rrd_diagnostics.bank_address;
  if(!rbg_close_or_defer(vab))f_native_vab_close(vab);
  if(known&&*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)==0)rrd_diagnostics.vab_closed=1;
  if(cookie==1)f_native_leave();return;
 }
 rrd_diagnostics.vab_deferred=1;rrd_main_service();if(cookie==1)f_native_leave();
}
void rrd_request_stop(void){if(rrd_held())rrd_diagnostics.stop_requested=1;}
void rrd_service(void){
 int cookie;rbg_tail_service();if(!rrd_held())return;cookie=enter();count(&rrd_diagnostics.service_calls);
 if(rra_service(&rrd_sidecar))rrd_diagnostics.fault=1;
 /* IRQ/tail service only observes quiescence. NEVER enter the native allocator
  * here: main could have been interrupted inside VabOpen/SpuMalloc. */
 leave(cookie);
}
void rrd_main_service(void){
 int cookie;rbg_main_service();if(!rrd_held())return;cookie=enter();
 /* Invoked only by the seven original MAIN VabClose callers or MAIN BGM API
  * wrappers, never the IRQ tail. Native busy==1 also rejects nested allocator
  * or transfer setup. Existing checked allocation identity is revalidated. */
 if(read32(0,0x8012d010u)!=1||!stamp(0).qualified){leave(cookie);return;}
 if(rrd_diagnostics.seq_closed&&rrd_diagnostics.vab_deferred&&!rrd_diagnostics.vab_closed&&rra_bank_ready(&rrd_sidecar)){
  if(rbg_status()->generation[rrd_diagnostics.bank]!=rrd_diagnostics.native_generation||*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)!=1||read32(0,0x80151308u+4*rrd_diagnostics.bank)!=rrd_diagnostics.bank_address||read32(0,0x801511e8u+4*rrd_diagnostics.bank)!=rrd_diagnostics.bank_header){rrd_diagnostics.fault=1;rrd_sidecar.unknown_force=1;leave(cookie);return;}
  {unsigned v;for(v=0;v<24;v++){
   const uint8_t*r=rrd_sidecar.layer->native->shadow->records+54*v;
   if(r[29]&&((uint32_t)r[24]|((uint32_t)r[25]<<8))==rrd_diagnostics.bank){rrd_diagnostics.fault=1;rrd_sidecar.unknown_force=1;leave(cookie);return;}
  }}
  f_native_vab_close((int)rrd_diagnostics.bank);
  /* Exact original VAB-use byte is verified by the linked instruction tests. */
  if(*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)==0)rrd_diagnostics.vab_closed=1;
  else{rrd_diagnostics.fault=1;rrd_sidecar.unknown_force=1;}
 }
 leave(cookie);
}
int rrd_finish_bank(void){
 int cookie,ready;if(!rrd_held())return 0;cookie=enter();
 ready=rrd_diagnostics.stop_requested&&rra_bank_ready(&rrd_sidecar)&&(!rrd_diagnostics.vab_deferred||rrd_diagnostics.vab_closed);
 if(ready){rrd_sidecar.pinned=0;rrd_diagnostics.bound=0;}
 leave(cookie);return ready;
}
const struct rrd_status*rrd_status(void){return &rrd_diagnostics;}
const struct rra_adapter*rrd_adapter(void){return &rrd_sidecar;}
void srwf_psf_vab_close_impl(int vab){rrd_vab_close(vab);}

/* History starts when loader activates the cold resident hooks, not at bind.
 * Same-VAB foreign assignments remain possible release tails until cold reset.
 * No same-ID/visible-zero shortcut clears this conservative history. */
void rrd_allocation_seen(unsigned v,int custom,uint64_t epoch){
 int cookie;if(custom||v>=24)return;cookie=f_native_enter();
 foreign_epoch[v]=epoch;foreign_pending|=1u<<v;
 if(cookie==1)f_native_leave();
}
void rrd_keyon_seen(uint32_t mask,int custom,const struct svl_context*epochs){
 unsigned v;int cookie,uncertain=0;
 if(custom)return;cookie=f_native_enter();
 if(mask&0xff000000u){if(foreign_pending)uncertain=1;}
 else for(v=0;v<24;v++)if(mask&(1u<<v)){
  uint32_t vab=read16(0,0x80150a90u+54*v+24);
  if(!epochs||!(foreign_pending&(1u<<v))||epochs->slots[v].epoch!=foreign_epoch[v]||vab>=16)uncertain=1;
  else rbg_observe_foreign(vab,v);
  foreign_pending&=~(1u<<v);
 }
 if(uncertain)rbg_poison_all(mask|foreign_pending);
 if(rrd_sidecar.layer&&rrd_diagnostics.bank<16&&rbg_status()->generation[rrd_diagnostics.bank]==rrd_diagnostics.native_generation&&rbg_poisoned(rrd_diagnostics.bank)&&!rrd_diagnostics.vab_closed&&rrd_diagnostics.bank_address&&*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)==1&&read32(0,0x80151308u+4*rrd_diagnostics.bank)==rrd_diagnostics.bank_address&&read32(0,0x801511e8u+4*rrd_diagnostics.bank)==rrd_diagnostics.bank_header){rrd_sidecar.pinned=1;rrd_diagnostics.bound=1;rrd_sidecar.unknown_force=1;rrd_diagnostics.fault=1;}
 if(rrd_held()&&rbg_poisoned(rrd_diagnostics.bank)){rrd_sidecar.unknown_force=1;rrd_diagnostics.fault=1;}
 if(cookie==1)f_native_leave();
}

int rrd_custom_owns(const struct snv_binding*n){return rrd_held()&&n==rrd_sidecar.layer->native&&n->session==rrd_diagnostics.session&&n->vab==rrd_diagnostics.bank;}
int rrd_prepare_restart(int owner,int vab,uint8_t*context){
 struct snv_binding*n=rrd_sidecar.layer?rrd_sidecar.layer->native:0;unsigned v;uint32_t flags;
 flags=read32(0,(uint32_t)(uintptr_t)(context+0x98));
 if(!flags)return 0;
 /* Native Stop's exact flag4 may be cleared only for this reconciled, quiet
  * END-context replay. Unknown flags and arbitrary stopped contexts stay refused. */
 if(flags!=4||rbg_status()->generation[rrd_diagnostics.bank]!=rrd_diagnostics.native_generation||*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)!=1||read32(0,0x80151308u+4*rrd_diagnostics.bank)!=rrd_diagnostics.bank_address||read32(0,0x801511e8u+4*rrd_diagnostics.bank)!=rrd_diagnostics.bank_header||rrd_held()||!rrd_diagnostics.stop_requested||rrd_diagnostics.seq_closed||!n||n->fault||n->session!=rrd_diagnostics.session||n->owner!=owner||n->vab!=vab||vab!=(int)rrd_diagnostics.bank||n->seq_context!=context||rrd_sidecar.unknown_force||rrd_sidecar.dirty_mask||rbg_poisoned(rrd_diagnostics.bank))return -1;
 for(v=0;v<24;v++)if(n->valid[v]||rrd_sidecar.slots[v].tracked||rrd_sidecar.slots[v].force_pending)return -1;
 *(volatile uint32_t*)(context+0x98)=0;return 0;
}
