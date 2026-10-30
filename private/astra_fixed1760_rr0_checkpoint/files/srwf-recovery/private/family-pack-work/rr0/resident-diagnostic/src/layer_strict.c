#include "layer_strict.h"
#include "rr0_resident_glue.h"
static void mark(struct lsp_policy*p,unsigned reason,uint32_t g,uint32_t id){if(!p->failure){p->failure=(uint8_t)reason;p->failed_generation=g;p->failed_id=id;}}
static int on(void*ctx,uint32_t g,uint32_t id,const struct sfl_event*e){struct lsp_policy*p=ctx;uint32_t dropped;int r;
 if(!p||!p->adapter||p->failure)return -1;
 dropped=p->adapter->dropped;
 /* Existing sln_on exposes failure as dropped++, not its native rc. Refuse
  * at the counter boundary before any native call; no wrap/saturation alias. */
 if(dropped==UINT32_MAX){p->adapter->fault=1;mark(p,LSP_COUNTER_LIMIT,g,id);return -1;}
 r=sln_on(p->adapter,g,id,e);
 if(r<0){mark(p,p->adapter->unresolved?LSP_UNRESOLVED:LSP_ON_FAILED,g,id);return -1;}
 if(p->adapter->dropped!=dropped){p->adapter->fault=1;mark(p,LSP_EXHAUSTED,g,id);return -1;}
 if(!r&&rrd_note_committed(p->adapter,g,id,e)){p->adapter->fault=1;mark(p,LSP_ON_FAILED,g,id);return -1;}
 return 0;
}
static void off(void*ctx,uint32_t g,uint32_t id){struct lsp_policy*p=ctx;if(!p||!p->adapter)return;rrd_musical_off(p->adapter,g,id);if(p->adapter->fault)mark(p,p->adapter->unresolved?LSP_UNRESOLVED:LSP_OFF_FAILED,g,id);}
static int control(void*ctx,uint32_t g,const struct sfl_event*e){struct lsp_policy*p=ctx;int r;if(!p||!p->adapter||p->failure)return -1;r=sln_control(p->adapter,g,e);if(r<0)mark(p,p->adapter->unresolved?LSP_UNRESOLVED:LSP_CONTROL_FAILED,g,0);return r;}
static void cancel(void*ctx,uint32_t g){struct lsp_policy*p=ctx;unsigned i;if(!p||!p->adapter)return;if(p->cancels!=UINT32_MAX)p->cancels++;rrd_cancel(p->adapter,g);p->remaining_known=0;for(i=0;i<24;i++)if(p->adapter->notes[i].live)p->remaining_known++;p->cancel_unresolved=p->adapter->unresolved;p->cancel_blocked=(uint8_t)(p->remaining_known||p->cancel_unresolved);if(p->cancel_blocked)mark(p,p->cancel_unresolved?LSP_UNRESOLVED:LSP_OFF_FAILED,g,0);}
int lsp_init(struct lsp_policy*p,struct sln_adapter*a,struct slc_io*out){if(!p||!a||!out)return -1;p->adapter=a;p->failure=LSP_NONE;p->failed_id=p->failed_generation=p->cancels=0;p->remaining_known=p->cancel_unresolved=p->cancel_blocked=0;out->context=p;out->on=on;out->off=off;out->control=control;out->cancel=cancel;return 0;}
static int matches(struct lsp_policy*p,struct slc_player*c){return p&&p->adapter&&c&&c->io.context==p&&c->io.on==on&&c->io.off==off&&c->io.control==control&&c->io.cancel==cancel;}
int lsp_stop(struct lsp_policy*p,struct slc_player*c,uint32_t g){int r;if(!matches(p,c))return SLC_INVALID;r=slc_stop(c,g);if(g==c->generation&&p->failure)return r<0?r:SLC_CALLBACK;return r;}
int lsp_step(struct lsp_policy*p,struct slc_player*c,uint32_t g,unsigned budget,int paused){int r;if(!matches(p,c))return SLC_INVALID;r=slc_step(c,g,budget,paused);if(g==c->generation&&p->failure){if(!c->retired)(void)slc_stop(c,g);return r<0?r:SLC_CALLBACK;}return r;}
