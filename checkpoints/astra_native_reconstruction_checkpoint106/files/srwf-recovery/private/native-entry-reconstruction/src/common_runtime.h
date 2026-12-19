#ifndef F_COMMON_RUNTIME_H
#define F_COMMON_RUNTIME_H
#include "common_player_v2.h"
struct lpr_diagnostics {uint32_t ticks,source_steps,at_sample,source_fraction,event_budget,record,quality_flags;uint8_t initialized,bound,busy,fault;};
int lpr_init(struct lp_ops);
int lpr_resolve(const uint8_t *,uint32_t,struct sr_resident_entry *);
int lpr_start(const struct sr_resident_entry *,struct snv_binding *,unsigned);
int lpr_set_bound(int);
int lpr_stop(void);
int lpr_pause(int);
int lpr_master(unsigned,unsigned);
void lpr_clock_tick(void);
void srwf_layer_tick_dispatch(void);
const struct lpr_diagnostics *lpr_status(void);
const struct lp2_player *lpr_player(void);
#endif
