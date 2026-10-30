#ifndef SRWF_RR0_RESIDENT_DIAGNOSTIC_GLUE_H
#define SRWF_RR0_RESIDENT_DIAGNOSTIC_GLUE_H
#include "rr0_native_adapter.h"
#include "rr0_run_domain.h"
#include "rr0_bank_generations.h"
/* Isolated explicit diagnostic build only; original-duration record9 capability.
 * All original VAB frees for the retained ID are deferred until SPU quiescence.
 * Native sequence Close may reset its context earlier: sample RAM is separate.
 */
struct rrd_status {uint32_t bound,record,generation,session,bank,bank_address,bank_header,service_calls,seq_closed,vab_deferred,vab_closed,fault,stop_requested,native_generation;};
int rrd_lifetime_init(const struct svl_context *);
int rrd_bind(struct sln_adapter *,unsigned record,uint32_t generation);
int rrd_note_committed(struct sln_adapter *,uint32_t,uint32_t,const struct sfl_event *);
void rrd_musical_off(struct sln_adapter *,uint32_t,uint32_t);
void rrd_cancel(struct sln_adapter *,uint32_t);
int rrd_pause(struct sln_adapter *,uint32_t);
void rrd_service(void);
void rrd_main_service(void);
void rrd_request_stop(void);
int rrd_custom_owns(const struct snv_binding *);
int rrd_prepare_restart(int owner,int vab,uint8_t *context);
void rrd_allocation_seen(unsigned voice,int custom,uint64_t epoch);
void rrd_keyon_seen(uint32_t mask,int custom,const struct svl_context *);
int rrd_is_layer(const struct sln_adapter *);
int rrd_held(void);
int rrd_seq_close_checked(int owner,int vab,uint8_t *context);
void rrd_vab_close(int vab);
int rrd_finish_bank(void);
const struct rrd_status *rrd_status(void);
const struct rra_adapter *rrd_adapter(void);
#endif
