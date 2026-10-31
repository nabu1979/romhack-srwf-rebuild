#ifndef SRWF_REBUILD_PREPARED_CLOCK_H
#define SRWF_REBUILD_PREPARED_CLOCK_H
#include "srwf_layer_clock.h"
#define SRB_PREPARED_MAGIC 0x53524250u
struct srb_score {
 const struct sfl_stream *first,*steady;
 const uint8_t *first_groups,*steady_groups;
 uint32_t first_count,steady_count;
 const struct slc_silent *first_silent,*steady_silent;
 uint32_t first_silent_count,steady_silent_count;
 const struct srwf_source_tempo *tempo;
 uint32_t initial_note_q8;
};
struct srb_prepared {struct slc_player initial;uint32_t magic;};
/* Boot/MAIN validation only, before publishing immutable resident data.
 * dst must be fresh and non-overlapping with input and any active clock.
 * On failure dst is unchanged. Never prepare in an audio interrupt. */
int srb_prepare(struct srb_prepared *,const struct srb_score *);
/* Constant-size state copy. No stream scan, allocation, I/O, native writes.
 * Caller has unbound and retired the previous playback before this call.
 * Prepared object AND all referenced score/tempo/sidecars stay immutable.
 * Validation responsibility is explicit: this is not a safe API for untrusted
 * or subsequently mutable data. Generation/last-id monotonicity is retained. */
int srb_start_prepared(struct slc_player *,const struct srb_prepared *,
                       uint32_t initial_id,struct slc_io,uint32_t *generation);
#endif
