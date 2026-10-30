#include "rr0_native_wrappers.h"
#include "rr0_bank_generations.h"
static struct rra_adapter *active;
int rra_wrapper_bind(struct rra_adapter*a){if(active&&!rra_can_unpin(active))return -1;active=a;return 0;}
void rra_wrap_enter(void){rbg_flush_enter();rra_flush_enter(active);}
void rra_wrap_emit(unsigned kind,uint32_t mask){rbg_flush_emit(kind,mask);rra_capture_emit(active,kind,mask);}
void rra_wrap_leave(void){rra_flush_leave(active);rbg_flush_leave();}
