#include "layer_player.h"
#include "resident_bank_internal.h"
static void zero(void*p,unsigned n){unsigned i;uint8_t*q=p;for(i=0;i<n;i++)q[i]=0;}
int lp_init(struct lp_player*p,struct lp_ops o){if(!p||!o.legacy_start||!o.legacy_step||!o.legacy_stop||!o.unbind||!o.close)return LP_INVALID;zero(p,sizeof *p);p->ops=o;slc_init(&p->clock);sln_init(&p->layer);return 0;}
static int prepare(struct lp_workspace*w,struct lp_player*p,const struct sr_song*s,const struct lp_assets*a,struct snv_binding*n,struct slc_player*c,struct slp_state*profile){
 struct slc_io io;uint32_t g;unsigned i;
 if(!a||a->song!=s||!a->tempo||!n||n->fault||!a->mapping||a->mapping_count!=s->region_count)return LP_INVALID;
 for(i=0;i<24;i++)if(n->valid[i])return LP_BUSY;
 if(slp_init(profile,s->profile)||sfl_open(&w->first,s->score,s->score_size,s->programs,s->samples,s->regions,s->region_count))return LP_INVALID;
 if(a->steady&&sfl_open(&w->steady,a->steady,a->steady_size,s->programs,s->samples,s->regions,s->region_count))return LP_INVALID;
 if(!a->steady&&(a->steady_size||a->steady_count||a->steady_silent_count))return LP_INVALID;
 /* Validate actual bridge using scratch adapter: no callbacks/native writes. */
 {sln_init(&w->scratch);if(slp_native_bind(&w->scratch,n,a->mapping,a->mapping_count,profile,p->selected.generation+1))return LP_INVALID;}
 slc_init(c);c->generation=p->selected.generation;c->retired=1;
 if(lsp_init(&p->strict,&p->layer,&io))return LP_INVALID;
 return slc_start_source(c,&w->first,a->steady?&w->steady:0,a->first_groups,a->first_count,a->steady_groups,a->steady_count,a->first_silent,a->first_silent_count,a->steady_silent,a->steady_silent_count,a->tempo,a->initial_note_q8,n->last_note,io,&g)?LP_INVALID:0;
}
static int start(struct lp_workspace*w,struct lp_player*p,const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,struct snv_binding*n,const struct sr_resident_ticket*t,uint32_t ticket_generation,uint32_t policy){
 uint32_t i;int found=0,r;
 if(!p||!b||!s||!p->ops.close)return LP_INVALID;
 if(p->selected.pinned||p->active||p->fault||p->selected.generation==UINT32_MAX)return LP_BUSY;
 if(t){
  struct sr_resident_entry selected;
  /* This player still owns the legacy profile bridge. A source-v2 ticket is
   * never silently reinterpreted as the old common-phase calculator. */
  if(policy!=SR_RESIDENT_LEGACY_PROFILE||sr_resident_validate_selected_locked(w,t,p,b,s,a,ticket_generation,policy,&selected))return LP_INVALID;
 }else if(sr_validate(b))return LP_INVALID;
 for(i=0;i<b->count;i++)if(s==b->songs+i)found=1;
 if(!found)return LP_INVALID;
 if(s->kind==SR_LAYER_V2){r=prepare(w,p,s,a,n,&w->next,&w->profile);if(r)return r;}
 else if(a||n)return LP_INVALID;
 if(sr_pin(&p->selected,b,s))return LP_BUSY;
 p->active=1;p->paused=0;p->unbound=p->stopped=0;p->assets=a;p->native=n;
 if(s->kind==SR_LEGACY_V1)r=p->ops.legacy_start(p->ops.context,s,p->selected.generation);
 else {p->profile=w->profile;p->clock=w->next;r=slp_native_bind(&p->layer,n,a->mapping,a->mapping_count,&p->profile,p->selected.generation);}
 if(r){p->fault=1;return LP_FAILED;}return 0;
}
int lp_pause(struct lp_player*p,uint32_t g,int paused){if(!p||!p->selected.pinned||g!=p->selected.generation)return LP_STALE;if(p->unbound||p->fault)return LP_BUSY;p->paused=(uint8_t)(paused!=0);return 0;}
int lp_step(struct lp_player*p,uint32_t g,unsigned budget,uint32_t phase){int r;
 if(!p||!p->selected.pinned||g!=p->selected.generation)return LP_STALE;
 if(p->fault||p->unbound||!p->active)return LP_BUSY;
 if(p->paused)return 0;
 if(p->selected.song->kind==SR_LEGACY_V1)r=p->ops.legacy_step(p->ops.context,g,budget,0);
 else {r=sln_refresh(&p->layer,g,phase);if(!r)r=lsp_step(&p->strict,&p->clock,g,budget,0);if(r)(void)lsp_stop(&p->strict,&p->clock,g);}
 if(r){p->fault=1;return LP_FAILED;}return 0;
}
int lp_stop(struct lp_player*p,uint32_t g){int r;unsigned i;
 if(!p||!p->selected.pinned||g!=p->selected.generation)return LP_STALE;
 if(!p->unbound){if(p->ops.unbind(p->ops.context,g)){p->fault=1;return LP_FAILED;}p->unbound=1;p->active=0;}
 if(!p->stopped){
  if(p->selected.song->kind==SR_LEGACY_V1){if(p->ops.legacy_stop(p->ops.context,g)){p->fault=1;return LP_FAILED;}}
  else {r=lsp_stop(&p->strict,&p->clock,g);if(r)p->fault=1;
   if(p->layer.bound||p->layer.unresolved||p->native->fault)return LP_FAILED;
   for(i=0;i<24;i++)if(p->layer.notes[i].live||p->layer.tails[i].token.valid||p->native->valid[i])return LP_FAILED;
  }p->stopped=1;
 }
 if(p->ops.close(p->ops.context,p->selected.song,g)){p->fault=1;return LP_FAILED;}
 if(sr_release(&p->selected,g,1)){p->fault=1;return LP_FAILED;}
 p->assets=0;p->native=0;return p->fault?LP_FAILED:0;
}

int lp_start(struct lp_workspace*w,struct lp_player*p,const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,struct snv_binding*n){int r;
 if(!w)return LP_INVALID;
 if(w->busy)return LP_BUSY;
 w->busy=1;r=start(w,p,b,s,a,n,0,0,0);w->busy=0;return r;
}

int lp_start_resident(struct lp_workspace*w,struct lp_player*p,const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,struct snv_binding*n,const struct sr_resident_ticket*t,uint32_t ticket_generation,uint32_t policy){int r;
 if(!w||!t)return LP_INVALID;
 if(w->busy)return LP_BUSY;
 w->busy=1;r=start(w,p,b,s,a,n,t,ticket_generation,policy);w->busy=0;return r;
}
