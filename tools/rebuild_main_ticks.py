"""Experimental MAIN dispatch: native tail posts ticks, MAIN consumes at most four per hook."""
def generate(entry,pump):
 def rep(s,a,b):
  if s.count(a)!=1:raise ValueError('source shape '+a)
  return s.replace(a,b)
 entry=rep(entry,'void srwf_native_tick_dispatch_impl(void){','static void srwf_main_tick_body(void){')
 entry=rep(entry,' lpr_rr0_service(); /* even idle, paused, stopped, unbound or faulted */',' /* Native IRQ retains the bank observer; score is dispatched by MAIN. */')
 entry='#include "main_ticks.h"\n'+entry+'''
struct srmt_queue srwf_main_ticks;
void srwf_native_tick_dispatch_impl(void){
 lpr_rr0_service();
 srmt_post(&srwf_main_ticks);
}
/* Called outside the pump's critical section. Individual native transactions
 * retain their own exclusion; CD and native Flush may run between notes. */
void srwf_main_tick_drain(void){
 unsigned i;
 for(i=0;i<4;i++){
  int enabled=enter(0),take=srmt_take(&srwf_main_ticks);
  if(enabled==1)leave(0);
  if(!take)break;
  srwf_main_tick_body();
 }
}
'''
 pump='extern void srwf_main_tick_drain(void);\n'+pump
 pump=rep(pump,' if(cookie==1)f_native_leave();\n return srq_wait(', ' if(cookie==1)f_native_leave();\n /* Never run foreground score if the caller already holds exclusion. */\n if(cookie==1)srwf_main_tick_drain();\n return srq_wait(')
 return entry,pump
