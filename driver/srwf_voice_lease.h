#ifndef SRWF_VOICE_LEASE_H
#define SRWF_VOICE_LEASE_H
#include <stdint.h>
#define SVL_VOICES 24
/* HOST MODEL, not an installed game hook. All calls and guarded game writes
 * require one caller-held original-engine critical section. Every original
 * allocation/release/reset/reassignment mutation MUST invoke svl_observe before
 * mutation, even when owner/program/key bytes stay identical, if svl_owned is
 * used alone. A native composed guard may omit invalidation-only observations
 * ONLY under the bounded svl+svs theorem in docs/PS1_VOICE_TRANSACTION.md;
 * then svl_owned alone is NEVER permission to write native state. */
enum svl_mutation { SVL_ASSIGN, SVL_RELEASE, SVL_RESET, SVL_ALLOCATION_UPDATE };
struct svl_slot { uint64_t epoch,note; uint8_t active,leased; };
struct svl_context { struct svl_slot slots[SVL_VOICES]; uint32_t session; uint8_t poisoned; };
struct svl_token { uint64_t epoch,note; uint32_t session; uint8_t voice; };
struct svl_batch { struct svl_token tokens[SVL_VOICES]; uint8_t count,state; };
/* Initialize once per engine lifetime. Do not reinitialize while tokens exist. */
void svl_init(struct svl_context *);
int svl_session(struct svl_context *,uint32_t session);
int svl_observe(struct svl_context *,unsigned voice,enum svl_mutation);
/* Batch must initially be zero-initialized. Cancel before reusing a committed
 * batch. Capture only successful original allocations. This does NOT allocate/reserve
 * voices, call KeyOn, or provide rollback for prior original-engine writes. */
int svl_prepare(const struct svl_context *,struct svl_batch *,uint64_t note,
                const uint8_t *voices,unsigned count);
/* Validates every captured epoch before granting ANY lease. No game writes. */
int svl_commit(struct svl_context *,struct svl_batch *);
int svl_owned(const struct svl_context *,struct svl_token);
/* Revoke only still-matching leases from this batch; never invokes KeyOff.
 * Caller must handle actual audio retirement through a separately verified ABI. */
void svl_cancel(struct svl_context *,struct svl_batch *);
#endif
