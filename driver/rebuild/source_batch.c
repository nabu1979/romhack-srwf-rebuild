#include "source_batch.h"
static unsigned quiet_span(const struct slc_player *p,unsigned left) {
 unsigned i,n=left; uint32_t inc=p->tempo.increment_q8,q; int any=0;
 if(!inc||inc>65535)return 0;
 /* Equality consumes the segment but does not transition until next step. */
 q=p->tempo.remaining_q8/inc;if(q<n)n=(unsigned)q;
 if(!p->ended){
  if(p->remaining_q8<=0)return 0;
  q=((uint32_t)p->remaining_q8-1)/inc;if(q<n)n=(unsigned)q;
 }
 if(!n)return 0;
 for(i=0;i<SLC_GATES;i++)if(p->gates[i].active){
  any=1;if(p->gates[i].remaining_q8<=0)return 0;
  q=((uint32_t)p->gates[i].remaining_q8-1)/inc;if(q<n)n=(unsigned)q;
 }
 /* The reference turns running off on the next ended/drained step. */
 return p->ended&&!any?0:n;
}
int srb_advance(struct slc_player *p,uint32_t g,unsigned steps,unsigned budget,
                int paused,struct srb_work *work) {
 unsigned left=steps,i,n; int r;
 if(!p||p->magic!=SLC_MAGIC||!steps||steps>9)return SLC_INVALID;
 if(g!=p->generation)return SLC_STALE;
 if(!p->running||paused)return SLC_OK;
 if(!budget||budget>100000)return SLC_INVALID;
 while(left&&p->running){
  n=quiet_span(p,left);
  if(n){
   uint32_t delta=n*p->tempo.increment_q8;
   for(i=0;i<SLC_GATES;i++)if(p->gates[i].active)p->gates[i].remaining_q8-=(int32_t)delta;
   p->tempo.remaining_q8-=delta;
   if(!p->ended)p->remaining_q8-=(int32_t)delta;
   left-=n;if(work)work->skipped_steps+=n;
  }else{
   r=slc_step(p,g,budget,0);--left;if(work)++work->full_steps;
   if(r)return r;
  }
 }
 return SLC_OK;
}
