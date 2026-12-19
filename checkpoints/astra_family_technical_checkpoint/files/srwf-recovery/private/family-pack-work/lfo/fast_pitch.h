#ifndef SRWF_UNCONNECTED_FAST_PITCH_H
#define SRWF_UNCONNECTED_FAST_PITCH_H
#include "srwf_release_tail.h"

/* UNCONNECTED. The caller must hold the same verified exclusion as original
 * allocator/Flush. No IRQ installation, lock acquisition, allocator or Flush.
 * Initialize once per engine lifetime; invalidate BEFORE stop/pause/unbind or
 * engine/context memory reuse. Never reset this serial while callbacks exist.
 * A returned publication serial is an identity check, not a native voice grant.
 */
struct fpp_gate {
 struct svl_context *epochs;
 struct svs_adapter *adapter;
 struct sov_masks masks;
 uint8_t *records,*shadow,*dirty;
 struct svl_token live;
 struct srt_token tail;
 uint32_t serial;
 uint8_t enabled,kind,poisoned;
};

void fpp_init(struct fpp_gate *);
/* Publish only at an authenticated post-normal-Flush onset barrier. Absence of
 * a pending KON alone is NOT hardware onset proof. This function checks native
 * authority and masks but cannot establish the caller's Flush provenance.
 * Returns0 on success, -1 on invalid/rejected input. Existing active gate rejects.
 */
int fpp_publish_live_locked(struct fpp_gate *,struct svl_context *,
 struct svs_adapter *,struct sov_masks,struct svl_token,uint32_t *out_serial);
/* Only the immediate live -> ordinary gate-release transition is permitted:
 * same note/session/voice, exactly one release epoch, and existing strict tail
 * snapshot predicate. The old publication becomes stale. No hardware writes.
 */
int fpp_publish_tail_locked(struct fpp_gate *,uint32_t old_serial,
 const struct srt_token *,uint32_t *out_serial);
/* Explicit stop/unbind invalidation. Wrap poisons permanently; no serial reuse. */
void fpp_disable_locked(struct fpp_gate *);
/* Exactly one halfword hardware pitch write on success; no gain/ADSR/start,
 * KON/KOFF/EON/noise write or pending-mask consumption. LIVE also updates native
 * base pitch; TAIL preserves the full native record and its zero base pitch.
 * Preserve every dirty bit except consumed pitch bit0x04. Unsupported dirty bits
 * refuse. spu_base points at a caller-validated >=384-byte voice-register span.
 * Return0 success, +1 stale authority/publication, -1 invalid input/conflict.
 * Rejection changes neither engine/owned state nor MMIO.
 */
int fpp_apply_locked(struct fpp_gate *,uint32_t serial,uint16_t pitch,
 volatile uint16_t *spu_base,uint32_t spu_bytes);
#endif
