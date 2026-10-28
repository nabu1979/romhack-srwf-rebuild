#ifndef OWNED_COMMIT_H
#define OWNED_COMMIT_H
#include "srwf_release_tail.h"
/* UNCONNECTED candidate. Caller holds the SAME verified critical section as
 * original allocator/Flush. Sink must be infallible/nonreentrant. No IRQ install.
 * Known committed EON/NON are a prerequisite, not inferred from pending shadow.
 * This prototype rejects a change to either global mode. */
struct oc_sink { void *context; void (*write16)(void *,uint32_t,uint16_t); };
int oc_live_locked(struct svl_context *,struct svs_adapter *,struct sov_masks,
 struct svl_token,uint32_t desired_eon,uint32_t committed_eon,
 uint32_t desired_non,uint32_t committed_non,struct oc_sink);
int oc_tail_locked(struct svl_context *,struct svs_adapter *,struct sov_masks,
 const struct srt_token *,struct oc_sink);
#endif
