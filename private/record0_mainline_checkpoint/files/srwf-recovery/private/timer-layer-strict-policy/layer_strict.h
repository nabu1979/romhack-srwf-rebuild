#ifndef LAYER_STRICT_H
#define LAYER_STRICT_H
#include "srwf_layer_native.h"
#include "srwf_layer_clock.h"
enum lsp_failure {LSP_NONE=0,LSP_EXHAUSTED=1,LSP_ON_FAILED=2,LSP_UNRESOLVED=3,LSP_OFF_FAILED=4,LSP_CONTROL_FAILED=5,LSP_COUNTER_LIMIT=6};
struct lsp_policy {struct sln_adapter *adapter;uint32_t failed_id,failed_generation,cancels;uint8_t failure,remaining_known,cancel_unresolved,cancel_blocked;};
/* Fresh policy object only, adapter/lifetimes owned by caller. No source-driver
 * mutation. Attach resulting callbacks to a separate diagnostic source clock.
 * Native allocation policy/regions/group-off semantics are unchanged. */
int lsp_init(struct lsp_policy *,struct sln_adapter *,struct slc_io *);
/* Calls existing slc_step; turns callback/off failure into generation-local stop.
 * Existing cancel retires known current tokens only. Never frees VAB/sample RAM,
 * clears native fault/unresolved, calls global KeyOff or resets the engine. */
int lsp_stop(struct lsp_policy *,struct slc_player *,uint32_t generation);
int lsp_step(struct lsp_policy *,struct slc_player *,uint32_t generation,unsigned budget,int paused);
#endif
