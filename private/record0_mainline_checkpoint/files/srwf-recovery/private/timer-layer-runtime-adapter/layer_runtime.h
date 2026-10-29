#ifndef LAYER_RUNTIME_H
#define LAYER_RUNTIME_H
#include "layer_player.h"
/* Single static instance. Link player/workspace/diagnostics into reserved
 * expansion RAM. Init once after BSS initialization; no fault-erasing reset. */
struct lpr_diagnostics {uint32_t ticks,source_steps,phase,tick_fraction,source_fraction,event_budget;uint8_t initialized,bound,busy,fault;};
int lpr_init(struct lp_ops);
int lpr_start(const struct sr_bank *,const struct sr_song *,const struct lp_assets *,struct snv_binding *,unsigned event_budget);
int lpr_stop(void);
int lpr_pause(int);
int lpr_master(unsigned,unsigned);
/* unbind callback may call set_bound(0) while busy. Never recursively stop.
 * Caller must still invoke original owner Stop/Close even if custom stop fails.
 * A static resident bank must remain valid beyond logical pin release. */
int lpr_set_bound(int);
void srwf_native_tick_dispatch(void);
const struct lpr_diagnostics *lpr_status(void);
const struct lp_player *lpr_player(void);
#endif
