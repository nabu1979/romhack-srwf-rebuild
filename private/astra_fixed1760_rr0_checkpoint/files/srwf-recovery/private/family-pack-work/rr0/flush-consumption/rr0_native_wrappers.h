#ifndef SRWF_OPT_IN_RR0_NATIVE_WRAPPERS_H
#define SRWF_OPT_IN_RR0_NATIVE_WRAPPERS_H
#include "rr0_native_adapter.h"
/* Bind only while wrappers/callbacks cannot execute. NULL unbind only after
 * bank lifetime reconciliation; the caller never reuses a live sidecar. */
int rra_wrapper_bind(struct rra_adapter *);
void rra_wrap_enter(void);
void rra_wrap_emit(unsigned,uint32_t);
void rra_wrap_leave(void);
void rra_native_flush_wrapper(void);
void rra_native_emit_wrapper(unsigned,uint32_t);
#endif
