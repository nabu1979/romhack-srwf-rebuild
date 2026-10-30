#ifndef SRWF_RR0_DIAGNOSTIC_RUN_DOMAIN_H
#define SRWF_RR0_DIAGNOSTIC_RUN_DOMAIN_H
#include <stdint.h>
#include "rr0_natural.h"
#define RQD_ORIGINAL_SHA256 "8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d"
#define RQD_BIOS_SHA256 "e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28"
#define RQD_CORE_REVISION "dd4a0eb77"
/* This is an explicit diagnostic launch attestation, NOT guest discovery.
 * NORMAL_WRITERS is the stated bounded title/menu/BGM-route assumption:
 * only authenticated SetRCnt/ResetRCnt or otherwise non-forward counter writes;
 * no unqualified TARGET-only writer. It is NOT proved by equal snapshots. */
#define RQD_TITLE_MENU_BGM_ONLY 1u
#define RQD_NO_CHEAT_DEBUG_WRITERS 2u
#define RQD_NO_STATE_CONFIG_TRANSITIONS 4u
#define RQD_NORMAL_WRITERS 8u
#define RQD_IRQ9_OFF_CONTINUITY 16u
#define RQD_REQUIRED_FLAGS 31u
struct rqd_launch {
 const char *original_sha256,*bios_sha256,*core_revision;
 uint32_t run_id,flags;
 uint16_t cpu_percent,ram_mib;
};
struct rqd_io {
 void *context;
 uint16_t (*read16)(void *,uint32_t);
 uint32_t (*read32)(void *,uint32_t);
};
enum rqd_reason {
 RQD_INIT=1,RQD_RESET,RQD_CONFIG,RQD_SAVESTATE,RQD_RELOAD,
 RQD_ROUTE_EXIT,RQD_GUEST_MISMATCH,RQD_SHUTDOWN
};
struct rqd_domain {uint32_t run_id,reason;uint8_t active,attempted;};
/* Zero-initialize only at cold resident construction, before any callbacks.
 * Arm once per object lifetime, only after verified loader + explicit launch
 * attestation. Cold reset/reload requires new external run_id; no saved state.
 * Reinitializing this object while any adapter/bank hazard exists is forbidden. */
int rqd_begin(struct rqd_domain *,const struct rqd_launch *);
/* Invalidation is permanent for this object. Retain all native/bank hazards. */
void rqd_invalidate(struct rqd_domain *,enum rqd_reason);
/* Caller holds existing native exclusion. Reads only native RAM pointer/mode,
 * SPUCNT and timer2 COUNT. No timer MODE read/write, no IRQ/timer ownership.
 * Endpoint guards detect observed mismatches, not ABA/host transitions. */
struct rrn_stamp rqd_stamp(struct rqd_domain *,struct rqd_io);
#endif
