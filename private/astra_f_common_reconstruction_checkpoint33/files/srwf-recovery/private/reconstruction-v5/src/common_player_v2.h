#ifndef SRWF_COMMON_PLAYER_V2_H
#define SRWF_COMMON_PLAYER_V2_H
#include "srwf_layer_native.h"
#include "resident_bank.h"
#include "lfo_player.h"

/* Opt-in source-profile player, not an IRQ or hardware-Flush implementation.
 * Every translation unit must use the same calculated-adapter header ABI.
 * A caller initializes the engine-global oscillator pool explicitly. No source
 * physical-slot phase, output sample time, or 60-Hz conversion is guessed here.
 * Pool, table, immutable bank and sample lifetimes remain externally owned.
 * All calls/pool/control writers must be serialized; local busy is a reentry
 * guard, not an interrupt lock. Sample-bank Close must establish native physical
 * safety independently; successful clock cancellation alone does not do that. */
struct lp2_player {
 struct lp_player base;
 struct slp2_native bridge;
 struct slr_pool *pool;
 uint8_t busy;
};
struct lp2_workspace {
 struct lp_workspace base;
 struct slp2_native scratch_bridge;
 struct lsp_policy scratch_strict;
};
/* Fresh storage only. Does not reinitialize or reset the supplied global pool. */
int lp2_init(struct lp2_player *,struct lp_ops,struct slr_pool *);
/* The ticket must have been boot-validated with owner=&player->base and the
 * explicit SOURCE_PROFILE_V2 policy. Unbind/close requirements match lp_player.
 * Native binding must be staged for this exact song by the external caller. */
int lp2_start(struct lp2_workspace *,struct lp2_player *,
 const struct sr_resident_ticket *,const struct sr_bank *,const struct sr_song *,
 const struct lp_assets *,uint32_t boot_generation,struct snv_binding *,uint32_t at_sample);
/* One EXISTING source-clock step, with explicit sample clock supplied by caller.
 * This does not choose score cadence, catch-up behavior, or a sampling rate. */
int lp2_step(struct lp2_player *,uint32_t generation,unsigned budget,uint32_t at_sample);
/* One serialized native callback containing 1..9 existing score-clock steps.
 * Caller supplies the existing cadence count and ONE physical sample time.
 * Refresh all values before the first step; later steps validate the same clock
 * and reap ownership without repeating an identical-time full value refresh.
 * Note/CC/bend/key-off callbacks still calculate immediately. No state is cached
 * across callbacks, pause/start/stop, or generations. No new IRQ/Flush/cadence.
 * Legacy lp2_step remains unchanged for callers with independently timed steps. */
#define LP2_CALLBACK_MAX_STEPS 9u
int lp2_callback(struct lp2_player *,uint32_t generation,unsigned steps,
 unsigned budget,uint32_t at_sample);
/* Modulation-only refresh. Does not advance score time or call native Flush.
 * Paused player leaves values untouched. Elapsed phase is caught up on resume. */
int lp2_refresh(struct lp2_player *,uint32_t generation,uint32_t at_sample);
int lp2_pause(struct lp2_player *,uint32_t generation,int paused);
int lp2_stop(struct lp2_player *,uint32_t generation,uint32_t at_sample);
#endif
