/* F game-BGM MAIN callback only. No IRQ free, polling, timer or new tick. */
#include "common_runtime.h"
#include "rr0_resident_glue.h"
#include <stdint.h>
extern int f_native_enter(void);
extern void f_native_leave(void);
struct rmp_status {uint32_t frames,pending_calls,ready_calls,busy_skips,closed,unpinned;};
struct rmp_status rmp_diagnostics;
static void count(uint32_t*p){if(*p!=UINT32_MAX)++*p;}
void rmp_main_service(unsigned after){
 int cookie=f_native_enter();int held=rrd_held();unsigned closed=rrd_status()->vab_closed;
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
 if(cookie==1)f_native_leave();
}
