#ifndef SRWF_RESIDENT_BANK_H
#define SRWF_RESIDENT_BANK_H
#include "layer_player.h"
#include "source_metadata.h"
#define SR_RESIDENT_MAX_SONGS 80u
#define SR_RESIDENT_MAX_RANGES 32u
#define SR_RESIDENT_LEGACY_PROFILE 1u
#define SR_RESIDENT_SOURCE_PROFILE_V2 2u
struct sr_resident_ticket; /* Defined only by this module, never caller-built. */
struct sr_resident_range {const void *base;uint32_t bytes;};
struct sr_resident_entry {
 const struct sr_song *song;const struct lp_assets *assets;
 const struct slm_region *source_metadata;const struct srp_tables *source_tables;
};
/* One fixed bank per engine lifetime. Fresh initialized owner, dispatch stopped,
 * no managed lifetime outstanding from this owner, serialized mainline only.
 * Unrelated original voices/SE need not be idle: validation has no native/MMIO
 * effects. Ranges must
 * identify REAL readable immutable resident storage, not untrusted addresses.
 * This module checks span arithmetic/membership, not CPU mapping/protection.
 * All bank, entry, song/profile/asset headers and referenced bytes stay immutable
 * and resident forever, including after failed Start/Stop/Close. No unload/reset
 * API. Owner/workspace/native mutable state must not alias immutable ranges.
 * build_id is a caller-authenticated build identity, not a signature or a hash
 * computation over the bank. Asset authenticity is an upstream loader duty.
 * Output changes only after full success. Failed boot can retry; successful boot
 * permanently locks this singleton even if a different output object is used. */
int sr_resident_boot_validate(struct lp_workspace *,struct lp_player *,
 const struct sr_bank *,const struct sr_resident_entry *,
 const struct sr_resident_range *,uint32_t range_count,
 uint32_t generation,uint32_t policy,const uint8_t build_id[32],
 const struct sr_resident_ticket **out);
/* Exact registered ticket/owner/bank/boot-generation/policy required. Up to80
 * SMALL descriptor/header comparisons; no other cue's stream/profile arrays are
 * deeply rescanned. Selected validation leaves owner/selection/native/output
 * unchanged on failure; workspace fields are disposable scratch (busy restored).
 * Scratch next.io uses dummy validation callbacks: never publish that player as
 * a running session; caller must construct its actual IO in its own prepare.
 * out must be a distinct valid writable object, not alias inputs/owner/workspace.
 * Snapshot equality is not arbitrary writable-RAM tamper resistance: a valid
 * payload-byte modification can evade syntax validation. Immutability remains
 * a mandatory trusted-engine contract. Never use a checksum as a substitute. */
int sr_resident_validate_selected(struct lp_workspace *,const struct sr_resident_ticket *,
 const struct lp_player *,const struct sr_bank *,const struct sr_song *,
 const struct lp_assets *,uint32_t generation,uint32_t policy,
 struct sr_resident_entry *out);
/* Uses the boot canonical route association via the existing <=80 resolver.
 * q is caller-owned readable original marker data, as with sr_resolve.
 * Nonmarker returns SR_NATIVE; errors/native leave out unchanged. */
int sr_resident_resolve(const struct sr_resident_ticket *,const struct lp_player *,
 const struct sr_bank *,uint32_t generation,uint32_t policy,
 const uint8_t *q,uint32_t bytes,struct sr_resident_entry *out);
#endif
