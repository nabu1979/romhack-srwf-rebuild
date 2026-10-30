#include "rr0_native_adapter.h"
static void zero(void*p,unsigned n){volatile uint8_t*d=p;while(n--)*d++=0;}
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t masks(const uint8_t*p){return (uint32_t)rd(p)|((uint32_t)rd(p+2)<<16);}
static void count(uint32_t*p){if(*p!=UINT32_MAX)++*p;}
static int direct(struct rra_adapter*a){return !(a->io.read32(a->io.context,0x8012d0a8u)&1u)&&a->io.read32(a->io.context,0x8012cfdcu)==0x1f801c00u;}
static int live_note(const struct sln_adapter*l,uint32_t note){unsigned i;for(i=0;i<24;i++)if(l->notes[i].live&&l->notes[i].id==note)return 1;return 0;}
static int owned(struct rra_adapter*a,unsigned v){
 struct snv_binding*n=a->layer->native;struct rra_slot*s=&a->slots[v];struct rrn_identity t=s->gate.identity;
 return s->tracked&&t.bank_generation==a->bank_generation&&t.voice==v&&n->valid[v]&&n->notes[v].epoch==t.epoch&&n->notes[v].note==t.note&&n->notes[v].session==t.session&&n->notes[v].voice==v&&svl_owned(n->epochs,n->notes[v])&&svs_owned(n->shadow,t.session,v,(uint32_t)t.note)&&live_note(a->layer,(uint32_t)t.note);
}
static int locked(struct rra_adapter*a){return a->layer->native->api.enter(a->layer->native->api.opaque);}
static void unlock(struct rra_adapter*a,int cookie){if(cookie==1)a->layer->native->api.exit(a->layer->native->api.opaque);}
static uint32_t endx(struct rra_adapter*a){uint32_t lo=a->io.read16(a->io.context,0x1f801d9cu);return lo|((uint32_t)a->io.read16(a->io.context,0x1f801d9eu)<<16);}
static uint32_t pending_off(struct rra_adapter*a){uint32_t lo=a->io.read16(a->io.context,0x1f801d8cu);return lo|((uint32_t)a->io.read16(a->io.context,0x1f801d8eu)<<16);}
static uint32_t pending(struct rra_adapter*a){uint32_t lo=a->io.read16(a->io.context,0x1f801d88u);return lo|((uint32_t)a->io.read16(a->io.context,0x1f801d8au)<<16);}
static int wait_consumed(struct rra_adapter*a,uint32_t on,uint32_t off,unsigned*budget){
 uint32_t p,q;
 while(*budget<RRA_POLL_LIMIT){
  ++*budget;(void)endx(a);p=pending(a);q=off?pending_off(a):0;count(&a->polls);
  if(!(p&on)&&!(q&off))return 1;
 }
 return 0;
}
int rra_init(struct rra_adapter*a,struct sln_adapter*l,struct rra_io io,uint32_t bank){
 unsigned i;if(!a||!l||!l->bound||l->fault||l->unresolved||!l->native||!bank||!io.read16||!io.read32||!io.stamp)return -1;
 for(i=0;i<24;i++)if(l->notes[i].live||l->tails[i].token.valid)return -1;
 if(sln_tail_mode(l,1))return -1;
 zero(a,sizeof *a);a->layer=l;a->io=io;a->bank_generation=bank;a->pinned=1;return 0;
}
int rra_track_locked(struct rra_adapter*a,uint32_t note,uint32_t certificate,unsigned policy){
 unsigned v;struct snv_binding*n;struct rrn_identity t;struct rra_slot*s;
 if(!a||!a->pinned)return -1;
 if(a->failed||!note||!certificate||policy!=RRA_FASTEST_LINEAR_SHIFT0){if(live_note(a->layer,note))a->unknown_force=1;return -1;}
 n=a->layer->native;
 for(v=0;v<24;v++)if(n->valid[v]&&n->notes[v].note==note)break;
 if(v==24||!live_note(a->layer,note)||!svl_owned(n->epochs,n->notes[v])||!svs_owned(n->shadow,n->session,v,note)||!(masks(n->masks.kon)&(1u<<v))||(masks(n->masks.kof)&(1u<<v))||rd(n->shadow->shadow+16*v+8)!=0x0cffu||rd(n->shadow->shadow+16*v+10)!=0x5fc0u){a->unknown_force=1;return -1;}
 s=&a->slots[v];if(s->force_pending||(s->tracked&&owned(a,v)))return -1;
 /* A new epoch may replace stale local state, never an owned held token. */
 if(s->tracked){a->unknown_force=1;s->gate.phase=RRN_STALE;s->tracked=0;}
 t.epoch=n->notes[v].epoch;t.note=note;t.session=n->session;t.voice=(uint8_t)v;t.bank_generation=a->bank_generation;t.sample_certificate=certificate;
 if(rrn_begin(&s->gate,t,&s->serial))return -1;
 s->tracked=1;return 0;
}
void rra_flush_enter(struct rra_adapter*a){
 if(!a||!a->pinned)return;
 if(a->active){if(a->depth!=UINT32_MAX)++a->depth;a->emit_bad=1;a->failed=1;count(&a->errors);return;}
 a->irq_cookie=locked(a);a->active=1;a->depth=1;a->emit_seen=0;a->koff_seen=0;a->emit_bad=0;a->emitted=0;a->emitted_koff=0;
 if(a->flush_serial==UINT32_MAX||!direct(a)){a->emit_bad=1;return;}++a->flush_serial;
}
void rra_capture_emit(struct rra_adapter*a,unsigned kind,uint32_t mask){
 if(!a||!a->active)return;
 if(kind>1||!direct(a)||(kind?a->emit_seen:a->koff_seen)){a->emit_bad=1;return;}
 if(kind){a->emit_seen=1;a->emitted=mask&0xffffffu;}
 else{a->koff_seen=1;a->emitted_koff=mask&0xffffffu;}
}
void rra_flush_leave(struct rra_adapter*a){
 unsigned v,budget=0;uint32_t target=0;struct snv_binding*n;struct rrn_stamp stamp;
 if(!a||!a->active)return;
 if(a->depth>1){--a->depth;return;}
 n=a->layer->native;
 for(v=0;v<24;v++)if(a->slots[v].tracked&&a->slots[v].gate.phase==RRN_QUEUED&&owned(a,v))target|=1u<<v;
 if(target&&(!a->emit_seen||a->emit_bad||!direct(a)||(target&~a->emitted)||(masks(n->masks.kon)|masks(n->masks.kof))&target)){
  a->failed=1;count(&a->errors);
  for(v=0;v<24;v++)if(target&(1u<<v))a->slots[v].gate.phase=RRN_FAILED;
 }else if(target){
  /* ENDX forces pending emulated samples; KON read alone does not. No same-half
   * writer can run between the exact native emit and this excluded observation.
   * Budget is bounded even if SPU/config is disabled or unexpectedly stationary.
   */
  if(!wait_consumed(a,target,0,&budget)){a->failed=1;count(&a->errors);for(v=0;v<24;v++)if(target&(1u<<v))a->slots[v].gate.phase=RRN_FAILED;}
  else{
   stamp=a->io.stamp(a->io.context);
   if(stamp.source!=RRN_TIMER2_CPU_MAX)stamp.qualified=0;
   for(v=0;v<24;v++)if(target&(1u<<v)){
    struct rra_slot*s=&a->slots[v];
    if(rrn_post_flush(&s->gate,s->serial,s->gate.identity,owned(a,v),a->flush_serial,masks(n->masks.kon),masks(n->masks.kof),stamp)){s->gate.phase=RRN_FAILED;a->failed=1;count(&a->errors);}else count(&a->consumed);
   }
  }
 }
 /* Capture force KOFF separately; never mistake Stop return or Close for silence. */
 for(v=0;v<24;v++)if(a->slots[v].force_pending&&!a->slots[v].koff_consumed){
  struct rra_slot*s=&a->slots[v];uint32_t bit=1u<<v;
  if(a->koff_seen&&!a->emit_bad&&direct(a)&&(a->emitted_koff&bit)&&!(a->emitted&bit)&&srt_owned_locked(n->epochs,n->shadow,n->masks,&s->released)){
   if(wait_consumed(a,bit,bit,&budget)){stamp=a->io.stamp(a->io.context);if(stamp.source!=RRN_TIMER2_CPU_MAX)stamp.qualified=0;rrn_clock_begin(&s->release_clock,stamp);s->koff_consumed=1;}
  }
 }
 a->active=0;a->depth=0;unlock(a,a->irq_cookie);
}
static int release_locked(struct rra_adapter*a,unsigned v,int force){
 struct rra_slot*s=&a->slots[v];struct snv_binding*n=a->layer->native;int action,rc;
 if(force)action=rrn_force(&s->gate,s->serial,s->gate.identity,owned(a,v));else action=RRN_NATURAL_RELEASE;
 if(action==RRN_NO_AUTHORITY){a->unknown_force=1;s->tracked=0;return 0;}
 if(action!=RRN_FORCE_RELEASE&&action!=RRN_NATURAL_RELEASE)return action==RRN_WAIT?0:-1;
 /* sln_off is the old ACTUAL native own-bit Stop implementation, not a second
  * musical gate. On native failure it preserves live token and selected bank.
  */
 sln_off(a->layer,a->layer->generation,(uint32_t)s->gate.identity.note);
 rc=live_note(a->layer,(uint32_t)s->gate.identity.note)?-1:0;
 if(!rc&&n->valid[v]&&n->notes[v].epoch==s->gate.identity.epoch)rc=-1;
 if(rrn_ack(&s->gate,s->serial,rc)){a->failed=1;count(&a->errors);return -1;}
 if(force){
  count(&a->forces);s->force_pending=1;s->koff_consumed=0;s->released=a->layer->tails[v].token;
  if(!s->released.valid){a->failed=1;count(&a->errors);}
 }else count(&a->releases);
 s->tracked=0;return 0;
}
void rra_gate(void*context,uint32_t generation,uint32_t note){
 struct rra_adapter*a=context;unsigned v;int cookie;if(!a||generation!=a->layer->generation)return;
 cookie=locked(a);
 for(v=0;v<24;v++)if(a->slots[v].tracked&&a->slots[v].gate.identity.note==note){
  int rc=rrn_request_gate(&a->slots[v].gate,a->slots[v].serial,a->slots[v].gate.identity,owned(a,v));
  if(rc==RRN_NO_AUTHORITY){a->unknown_force=1;a->slots[v].tracked=0;}else if(rc){a->failed=1;count(&a->errors);}unlock(a,cookie);return;
 }
 if(live_note(a->layer,note))a->unknown_force=1;
 sln_off(a->layer,generation,note);unlock(a,cookie);
}
int rra_service(struct rra_adapter*a){
 unsigned v;int cookie,rc=0;uint32_t x,on,off;struct rrn_stamp stamp;
 if(!a||!a->pinned)return -1;
 cookie=locked(a);
 /* Fresh COUNT precedes synchronized ENDX; pending native masks still checked. */
 stamp=a->io.stamp(a->io.context);if(stamp.source!=RRN_TIMER2_CPU_MAX)stamp.qualified=0;
 x=endx(a);on=masks(a->layer->native->masks.kon);off=masks(a->layer->native->masks.kof);
 for(v=0;v<24;v++)if(a->slots[v].tracked){
  struct rra_slot*s=&a->slots[v];int action=rrn_observe(&s->gate,s->serial,s->gate.identity,owned(a,v),stamp,x,on,off);
  if(action==RRN_NO_AUTHORITY){a->unknown_force=1;s->tracked=0;}
  else if(action==RRN_NATURAL_RELEASE){if(release_locked(a,v,0))rc=-1;}
  else if(action==RRN_ERROR){a->failed=1;count(&a->errors);rc=-1;}
 }
 for(v=0;v<24;v++)if(a->slots[v].force_pending&&a->slots[v].koff_consumed){
  struct rra_slot*s=&a->slots[v];struct snv_binding*n=a->layer->native;uint32_t bit=1u<<v;
  if(!srt_owned_locked(n->epochs,n->shadow,n->masks,&s->released)){a->failed=1;count(&a->errors);rc=-1;continue;}
  if(rrn_clock_observe(&s->release_clock,stamp)>=8&&s->release_clock.valid&&!(on&bit)&&!(off&bit)&&!(pending(a)&bit)&&!(pending_off(a)&bit)&&!(a->io.read16(a->io.context,0x1f801daau)&0x40u)&&a->io.read16(a->io.context,0x1f801c0cu+16*v)==0)s->force_pending=0;
 }
 unlock(a,cookie);return rc;
}
int rra_force_off(struct rra_adapter*a,uint32_t g,uint32_t note){
 unsigned v;int cookie,rc=0;if(!a||!a->pinned||g!=a->layer->generation)return -1;
 cookie=locked(a);
 for(v=0;v<24;v++)if(a->slots[v].tracked&&a->slots[v].gate.identity.note==note){rc=release_locked(a,v,1);unlock(a,cookie);return rc;}
 if(live_note(a->layer,note))a->unknown_force=1;
 sln_off(a->layer,g,note);if(live_note(a->layer,note))rc=-1;unlock(a,cookie);return rc;
}
int rra_pause(struct rra_adapter*a,uint32_t g){
 unsigned i;int rc=0,cookie;if(!a||!a->pinned||g!=a->layer->generation)return -1;
 cookie=locked(a);
 for(i=0;i<24;i++)if(a->layer->notes[i].live&&rra_force_off(a,g,a->layer->notes[i].id))rc=-1;
 for(i=0;i<24;i++)if(a->slots[i].tracked&&!live_note(a->layer,(uint32_t)a->slots[i].gate.identity.note)&&rra_force_off(a,g,(uint32_t)a->slots[i].gate.identity.note))rc=-1;
 unlock(a,cookie);return rc;
}
int rra_cancel(struct rra_adapter*a,uint32_t g){
 int cookie,rc;if(!a||!a->pinned||g!=a->layer->generation)return -1;
 cookie=locked(a);rc=rra_pause(a,g);
 if(!rc){sln_cancel(a->layer,g);rc=a->layer->bound||a->layer->unresolved?-1:0;}
 unlock(a,cookie);return rc;
}
int rra_stop(struct rra_adapter*a,uint32_t g,int(*stop)(void*),void*context){
 int cookie,rc;if(!a||!a->pinned||!stop||g!=a->layer->generation)return -1;
 cookie=locked(a);rc=rra_cancel(a,g);
 if(!rc)rc=stop(context)?-1:0;
 if(!rc)a->stopped=1;
 unlock(a,cookie);return rc;
}
int rra_close(struct rra_adapter*a,uint32_t g,int(*stop)(void*),int(*close)(void*),void*context){
 unsigned v;int cookie,rc;if(!a||!a->pinned||!close||g!=a->layer->generation)return -1;
 cookie=locked(a);rc=rra_stop(a,g,stop,context);
 if(!rc&&a->unknown_force)rc=1;
 if(!rc)for(v=0;v<24;v++)if(a->slots[v].force_pending){rc=1;break;}
 if(!rc&&(!direct(a)||(a->io.read16(a->io.context,0x1f801daau)&0x40u)))rc=-1;
 if(!rc&&close(context))rc=-1;
 if(!rc&&(!direct(a)||(a->io.read16(a->io.context,0x1f801daau)&0x40u)))rc=-1;
 if(!rc)a->pinned=0;
 unlock(a,cookie);return rc;
}
int rra_can_unpin(const struct rra_adapter*a){return a&&!a->pinned;}
