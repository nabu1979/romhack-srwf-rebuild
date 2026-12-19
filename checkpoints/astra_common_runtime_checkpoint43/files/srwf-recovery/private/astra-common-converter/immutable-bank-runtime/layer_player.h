#ifndef LAYER_PLAYER_H
#define LAYER_PLAYER_H
#include "song_route.h"
#include "layer_strict.h"
#include "srwf_layer_profile_native.h"
/* Supplement to frozen route ABI. All pointers remain immutable and alive from
 * start validation until successful close, including after any failure. */
struct lp_assets {
 const struct sr_song *song;
 const uint8_t *steady; uint32_t steady_size;
 const uint8_t *first_groups,*steady_groups; uint32_t first_count,steady_count;
 const struct slc_silent *first_silent,*steady_silent; uint32_t first_silent_count,steady_silent_count;
 const struct srwf_source_tempo *tempo;
 const struct sln_region *mapping; uint32_t mapping_count,initial_note_q8;
};
/* All calls mainline, serialized/nonreentrant with external dispatch stopped.
 * unbind synchronously removes ALL legacy/layer dispatch references.
 * legacy_stop returns success only after ownership reconciliation.
 * close returns success only after pending native operations/sample lifetime
 * are reconciled; it is NOT authorized by clock.retired alone. It may retain
 * resident banks. Nonzero callbacks preserve pin/context for audited recovery.
 * A failed legacy_start can have effects: legacy_stop/close are still required.
 * No callback may swap bank/profile/mapping/native pointers behind this object. */
struct lp_ops {
 void *context;
 int (*legacy_start)(void *,const struct sr_song *,uint32_t);
 int (*legacy_step)(void *,uint32_t,unsigned,int);
 int (*legacy_stop)(void *,uint32_t);
 int (*unbind)(void *,uint32_t);
 int (*close)(void *,const struct sr_song *,uint32_t);
};
/* Caller-owned dedicated expansion-RAM startup work area. Fresh-zero once,
 * never alias player/assets/native/input tables. No pointer into this area may
 * escape successful or failed start. Single mainline owner; busy blocks nested
 * lp_start on this workspace only, not step/stop/another workspace or
 * unsynchronized CPUs/IRQs. External nonreentry required. No heap allocation. */
struct lp_workspace {
 struct slc_player next;struct slp_state profile;struct sln_adapter scratch;
 struct sfl_stream first,steady;
 uint8_t busy;
};
enum lp_result {LP_OK=0,LP_INVALID=-1,LP_BUSY=-2,LP_STALE=-3,LP_FAILED=-4};
struct lp_player {
 struct sr_selection selected; struct lp_ops ops;
 struct slc_player clock; struct sln_adapter layer;
 struct slp_state profile; struct lsp_policy strict;
 const struct lp_assets *assets; struct snv_binding *native;
 uint8_t active,paused,fault,unbound,stopped;
};
/* Fresh storage only; no reset/recovery API that could erase live ownership. */
int lp_init(struct lp_player *,struct lp_ops);
/* Only idle -> start. Switch must explicitly stop/close old route first.
 * native binding is prevalidated/staged externally for this exact route; no
 * bank upload/allocation or native initialization is performed by this helper. */
int lp_start(struct lp_workspace *,struct lp_player *,const struct sr_bank *,const struct sr_song *,const struct lp_assets *,struct snv_binding *);
struct sr_resident_ticket;
/* Explicit resident-ticket path. Only legacy-profile policy is connected to
 * this fixed player; source-v2 ticket preparation is a separate opt-in caller
 * integration. No full-bank rescan, no validation skip flag, no unload implied. */
int lp_start_resident(struct lp_workspace *,struct lp_player *,const struct sr_bank *,
 const struct sr_song *,const struct lp_assets *,struct snv_binding *,
 const struct sr_resident_ticket *,uint32_t ticket_generation,uint32_t policy);
int lp_step(struct lp_player *,uint32_t,unsigned,uint32_t phase);
int lp_pause(struct lp_player *,uint32_t,int);
int lp_stop(struct lp_player *,uint32_t);
#endif
