/* F game-BGM MAIN callback only. No IRQ free, polling, timer or new tick. */
#include "common_runtime.h"
#include "rr0_resident_glue.h"
#include <stdint.h>
#include "rr0_main_probe.h"
extern int f_native_enter(void);
extern void f_native_leave(void);
struct rmp_status {uint32_t frames,pending_calls,ready_calls,busy_skips,closed,unpinned,blocked;};
struct rmp_status rmp_diagnostics;
static void count(uint32_t*p){if(*p!=UINT32_MAX)++*p;}

volatile struct rmp_probe rmp_latest,rmp_last_blocked;
static void publish(volatile struct rmp_probe*d,const struct rmp_probe*s){
 uint32_t serial=(d->sequence+2u)&~1u;
 d->sequence=serial|1u;
 d->phase=s->phase;d->frame=s->frame;d->generation=s->generation;
 d->reasons=s->reasons;d->dirty=s->dirty;d->tracked=s->tracked;d->force=s->force;
 d->state=s->state;d->bank_ready=s->bank_ready;d->generic_pending=s->generic_pending;d->native_busy=s->native_busy;
 d->errors=s->errors;d->rra_state=s->rra_state;d->consumed=s->consumed;d->releases=s->releases;
 d->sequence=serial;
}
static void capture(unsigned after,int blocked){
 const struct rra_adapter*a=rrd_adapter();const struct rrd_status*d=rrd_status();
 struct rmp_probe s;unsigned v;uint32_t tracked=0,force=0;
 /* Read only OWN retained slots and ordinary native-busy RAM. No extra MMIO,
  * stamp, Flush, timer, observer mutation, allocation or bank-ready shortcut. */
 for(v=0;v<24;v++){if(a->slots[v].tracked)tracked|=1u<<v;if(a->slots[v].force_pending)force|=1u<<v;}
 s.phase=0x52010000u|(after&1u);s.frame=rmp_diagnostics.frames;s.generation=d->generation;
 s.reasons=(!a->pinned?1u:0u)|(a->unknown_force?2u:0u)|(a->dirty_mask?4u:0u)|(tracked?8u:0u)|(force?16u:0u);
 s.dirty=a->dirty_mask;s.tracked=tracked;s.force=force;
 s.state=(rrd_held()?1u:0u)|(d->seq_closed?2u:0u)|(d->vab_deferred?4u:0u)|(d->vab_closed?8u:0u)|(d->stop_requested?16u:0u)|(d->fault?32u:0u);
 s.bank_ready=rra_bank_ready(a);s.generic_pending=rbg_pending();s.native_busy=*(volatile uint32_t*)0x8012d010u;
 s.errors=a->errors;s.rra_state=(a->pinned?1u:0u)|(a->failed?2u:0u)|(a->unknown_force?4u:0u)|(a->active?8u:0u)|(a->stopped?16u:0u);
 s.consumed=a->consumed;s.releases=a->releases;
 publish(&rmp_latest,&s);if(!after&&blocked)publish(&rmp_last_blocked,&s);
}

int rmp_main_service(unsigned after){
 int cookie=f_native_enter();int held=rrd_held(),blocked;unsigned closed=rrd_status()->vab_closed;
 if(!after)count(&rmp_diagnostics.frames);
 if(held&&rrd_status()->seq_closed&&rrd_status()->vab_deferred&&!closed){
  count(&rmp_diagnostics.pending_calls);
  if(rra_bank_ready(rrd_adapter()))count(&rmp_diagnostics.ready_calls);
  if(*(volatile uint32_t*)0x8012d010u!=1)count(&rmp_diagnostics.busy_skips);
 }
 /* Keep ONE outer native exclusion through guard/free, finish_bank and
  * selected descriptor release. The IRQ tail may observe only, never free. */
 lpr_rr0_main_service();
 if(!closed&&rrd_status()->vab_closed)count(&rmp_diagnostics.closed);
 if(held&&!rrd_held())count(&rmp_diagnostics.unpinned);
 /* The original queued-load failure path pops its command on OpenHead -1.
  * Do not dispatch another BGM command while a prior close is still retained.
  * Leave the ring unchanged and return bounded no-progress; other MAIN slots
  * and ordinary IRQ/tails still run. No fake allocation/success or retry loop. */
 blocked=rbg_pending()||(rrd_held()&&rrd_status()->seq_closed);
 if(!after&&blocked)count(&rmp_diagnostics.blocked);
 capture(after,blocked);
 if(cookie==1)f_native_leave();
 return blocked;
}
