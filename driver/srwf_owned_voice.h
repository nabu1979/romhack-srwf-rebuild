#ifndef SRWF_OWNED_VOICE_H
#define SRWF_OWNED_VOICE_H
#include "srwf_voice_lease.h"
#include "srwf_voice_shadow.h"
/* Staging composed adapter. Caller holds the SAME original-engine critical
 * section for observer, allocator, ownership checks and these operations.
 * Observer coverage must be established before native use. No installed hook.
 * Normal, non-noise, single-tone leases only; this does not allocate or free VB.
 */
struct sov_masks {uint8_t *kon,*kof;};
int sov_masks_init(struct sov_masks *,uint8_t *,uint32_t,uint8_t *,uint32_t);
int sov_apply_locked(struct svl_context *,struct svs_adapter *,struct svl_token,
                     struct svs_values);
/* Exact normal-release record fields; own-bit mask updates preserve foreign
 * pending KOF/KON, unlike native primitive's global KON &= ~pendingKOF.
 * Return success means key-off QUEUED, not audible tail finished or RAM free. */
int sov_stop_locked(struct svl_context *,struct svs_adapter *,struct sov_masks,
                    struct svl_token);
#endif
