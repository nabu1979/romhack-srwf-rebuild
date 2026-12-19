#include "common_player_v2.h"
#include "resident_bank_internal.h"
static void zero(void*p,unsigned n){volatile uint8_t*d=p;while(n--)*d++=0;}
static void copy(void*p,const void*q,unsigned n){volatile uint8_t*d=p;const volatile uint8_t*s=q;while(n--)*d++=*s++;}
int lp2_init(struct lp2_player*p,struct lp_ops ops,struct slr_pool*pool){
 if(!p||!pool||!pool->initialized||!ops.legacy_start||!ops.legacy_step||!ops.legacy_stop||!ops.unbind||!ops.close)return LP_INVALID;
 zero(p,sizeof *p);if(lp_init(&p->base,ops))return LP_INVALID;
 slp2_native_init(&p->bridge);p->pool=pool;return 0;
}
static int start(struct lp2_workspace*w,struct lp2_player*p,
 const struct sr_resident_ticket*t,const struct sr_bank*b,const struct sr_song*s,
 const struct lp_assets*a,uint32_t boot,struct snv_binding*n,uint32_t now){
 struct sr_resident_entry entry;struct slc_io io;uint32_t g;unsigned i;
 struct lp_player*q=&p->base;struct lp_workspace*x=&w->base;
 if(!q->ops.close||!p->pool||!n||n->fault)return LP_INVALID;
 if(q->selected.pinned||q->active||q->fault||q->selected.generation==UINT32_MAX)return LP_BUSY;
 if(sr_resident_validate_selected_locked(x,t,q,b,s,a,boot,SR_RESIDENT_SOURCE_PROFILE_V2,&entry)||s->kind!=SR_LAYER_V2)return LP_INVALID;
 for(i=0;i<24;i++)if(n->valid[i])return LP_BUSY;
 /* Selected validator populated only caller scratch. Rebind a scratch adapter
  * to prove actual native/metadata/pool admission without callbacks or writes. */
 sln_init(&x->scratch);slp2_native_init(&w->scratch_bridge);
 if(slp2_native_bind(&w->scratch_bridge,&x->scratch,n,a->mapping,a->mapping_count,
    &x->profile,entry.source_metadata,entry.source_tables,p->pool,
    q->selected.generation+1,now))return LP_INVALID;
 if(lsp_init(&w->scratch_strict,&q->layer,&io))return LP_INVALID;
 slc_init(&x->next);x->next.generation=q->selected.generation;x->next.retired=1;
 if(slc_start_source(&x->next,&x->first,a->steady?&x->steady:0,
    a->first_groups,a->first_count,a->steady_groups,a->steady_count,
    a->first_silent,a->first_silent_count,a->steady_silent,a->steady_silent_count,
    a->tempo,a->initial_note_q8,n->last_note,io,&g))return LP_INVALID;
 if(sr_pin(&q->selected,b,s))return LP_BUSY;
 /* From pin onward preserve failures/lifetime, exactly as the old player.
  * Repoint the copied IO context: no workspace pointer may escape success. */
 q->active=1;q->paused=0;q->unbound=q->stopped=0;q->assets=a;q->native=n;
 copy(&q->profile,&x->profile,sizeof q->profile);
 copy(&q->clock,&x->next,sizeof q->clock);
 copy(&q->strict,&w->scratch_strict,sizeof q->strict);q->clock.io.context=&q->strict;
 if(slp2_native_bind(&p->bridge,&q->layer,n,a->mapping,a->mapping_count,
    &q->profile,entry.source_metadata,entry.source_tables,p->pool,g,now)){
  q->fault=1;return LP_FAILED;
 }
 return 0;
}
int lp2_start(struct lp2_workspace*w,struct lp2_player*p,const struct sr_resident_ticket*t,
 const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,
 uint32_t boot,struct snv_binding*n,uint32_t now){int r;
 if(!w||!p)return LP_INVALID;if(w->base.busy||p->busy)return LP_BUSY;
 w->base.busy=1;p->busy=1;r=start(w,p,t,b,s,a,boot,n,now);p->busy=0;w->base.busy=0;return r;
}
static int ready(struct lp2_player*p,uint32_t g){
 if(!p||!p->base.selected.pinned||p->base.selected.generation!=g)return LP_STALE;
 if(p->busy||p->base.fault||p->base.unbound||!p->base.active)return LP_BUSY;
 return 0;
}
static int refresh(struct lp2_player*p,uint32_t g,uint32_t now){
 if(slp2_native_clock(&p->bridge,g,now))return LP_INVALID;
 if(slp2_native_refresh(&p->bridge,g,now)){
  (void)lsp_stop(&p->base.strict,&p->base.clock,g);p->base.fault=1;return LP_FAILED;
 }return 0;
}
int lp2_refresh(struct lp2_player*p,uint32_t g,uint32_t now){int r=ready(p,g);
 if(r)return r;if(p->base.paused)return 0;p->busy=1;r=refresh(p,g,now);p->busy=0;return r;
}
int lp2_step(struct lp2_player*p,uint32_t g,unsigned budget,uint32_t now){int r=ready(p,g);
 if(r)return r;if(p->base.paused)return 0;p->busy=1;r=refresh(p,g,now);
 if(!r&&lsp_step(&p->base.strict,&p->base.clock,g,budget,0)){
  (void)lsp_stop(&p->base.strict,&p->base.clock,g);p->base.fault=1;r=LP_FAILED;
 }p->busy=0;return r;
}
int lp2_callback(struct lp2_player*p,uint32_t g,unsigned steps,unsigned budget,uint32_t now){
 unsigned i;int r;
 /* Reject invalid batch length before clock/ownership/native state mutates.
  * Event-budget rejection retains the legacy lp2_step fail-stop semantics. */
 if(!steps||steps>LP2_CALLBACK_MAX_STEPS)return LP_INVALID;
 r=ready(p,g);if(r)return r;if(p->base.paused)return 0;
 p->busy=1;
 for(i=0;i<steps;i++){
  if(!i)r=refresh(p,g,now);
  else if(slp2_native_clock(&p->bridge,g,now))r=LP_INVALID;
  else if(sln_reap_calculated(&p->base.layer,g)){
   (void)lsp_stop(&p->base.strict,&p->base.clock,g);p->base.fault=1;r=LP_FAILED;
  }
  if(r)break;
  if(lsp_step(&p->base.strict,&p->base.clock,g,budget,0)){
   (void)lsp_stop(&p->base.strict,&p->base.clock,g);p->base.fault=1;r=LP_FAILED;break;
  }
 }
 p->busy=0;return r;
}
int lp2_pause(struct lp2_player*p,uint32_t g,int paused){int r;
 if(!p)return LP_INVALID;if(p->busy)return LP_BUSY;p->busy=1;r=lp_pause(&p->base,g,paused);p->busy=0;return r;
}
int lp2_stop(struct lp2_player*p,uint32_t g,uint32_t now){int r;
 if(!p)return LP_INVALID;if(p->busy)return LP_BUSY;
 if(!p->base.selected.pinned||p->base.selected.generation!=g)return LP_STALE;
 p->busy=1;
 /* A canceled adapter can remain pinned solely for a failed Close retry.
  * Its bridge is no longer present; do not require it to rebind just to close. */
 if(p->base.layer.bound&&slp2_native_clock(&p->bridge,g,now)){p->busy=0;return LP_INVALID;}
 r=lp_stop(&p->base,g);p->busy=0;return r;
}
