#ifndef SRWF_LAYER_CLOCK_H
#define SRWF_LAYER_CLOCK_H
#include "srwf_layer_stream.h"
#include "srwf_source_tempo.h"
#define SLC_GATES 32
#define SLC_MAGIC 0x534c4332u
enum slc_result { SLC_OK=0, SLC_INVALID=-1, SLC_STALE=-2, SLC_CAPACITY=-3,
 SLC_CALLBACK=-4, SLC_BUDGET=-5, SLC_OVERFLOW=-6 };
struct slc_io {
 void *context;
 /* on: negative fails; zero accepted; positive accepted/dropped. A dropped
  * note still consumes a conservative logical gate until its off callback. */
 int (*on)(void *,uint32_t generation,uint32_t id,const struct sfl_event *);
 void (*off)(void *,uint32_t generation,uint32_t id);
 int (*control)(void *,uint32_t generation,const struct sfl_event *);
 /* Must retire only this generation, including a partial on failure. */
 void (*cancel)(void *,uint32_t generation);
};
struct slc_silent { uint32_t before_event_index,tick,duration; uint8_t channel,key; };
struct slc_gate { uint32_t id; int32_t remaining_q8; uint8_t active,layers,channel,key,released; };
struct slc_player {
 struct sfl_stream first,steady;
 struct sfl_cursor cursor;
 struct sfl_event next,wire_next;
 struct srwf_source_tempo tempo;
 struct slc_io io;
 const uint8_t *first_groups,*steady_groups;
 const struct slc_silent *first_silent,*steady_silent;
 uint32_t first_silent_count,steady_silent_count,silent_index;
 struct slc_gate gates[SLC_GATES];
 uint32_t magic,generation,id,loops,last_tick;
 int32_t remaining_q8;
 uint8_t running,in_steady,boundary,ended,retired,pending_gate,pending_layers,grouped,wire_ready,next_silent;
};
/* Once on a fresh unbound object. Do not erase live ownership. */
void slc_init(struct slc_player *);
/* Paired looping streams, or steady=NULL for a nonloop first stream. No
 * embedded tempo; looping streams must be nonempty. Nonloop end drains gates
 * while tempo continues, then becomes inactive WITHOUT canceling release tails.
 * Explicit stop/restart still retires that generation. Streams,
 * region tables and tempo segments must stay immutable/alive. initial_note_q8
 * is an explicit countdown snapshot until FIRST EVENT (terminal boundary if empty), not startup inference.
 * initial_id must be >= prior clock ID and any backend last_note watermark.
 * Failed validation preserves current running session and generation_out. */
int slc_start(struct slc_player *,const struct sfl_stream *first,
 const struct sfl_stream *steady,const struct srwf_source_tempo *,
 uint32_t initial_note_q8,uint32_t initial_id,struct slc_io,uint32_t *generation_out);
/* Grouped API: sidecars contain one byte per wire event; note group head is
 * 1..32, continuation layers/control are zero. Arrays immutable and alive.
 * Sizes are derived from source event identity, NEVER inferred from same tick.
 * Legacy start above is a singleton-layer compatibility wrapper. */
int slc_start_grouped(struct slc_player *,const struct sfl_stream *first,
 const struct sfl_stream *steady,const uint8_t *first_groups,uint32_t first_count,
 const uint8_t *steady_groups,uint32_t steady_count,const struct srwf_source_tempo *,
 uint32_t initial_note_q8,uint32_t initial_id,struct slc_io,uint32_t *generation_out);
/* Full source sidecars. Silent timers have no fake wire/audio event. before
 * index is an exact source-order merge position, never a tick-only inference.
 * Silent timers still count and may issue matching own channel/key note-offs. */
int slc_start_source(struct slc_player *,const struct sfl_stream *,const struct sfl_stream *,
 const uint8_t *,uint32_t,const uint8_t *,uint32_t,
 const struct slc_silent *,uint32_t,const struct slc_silent *,uint32_t,
 const struct srwf_source_tempo *,uint32_t,uint32_t,struct slc_io,uint32_t *);
int slc_stop(struct slc_player *,uint32_t generation);
/* One eligible source update, NOT elapsed time or SCSP key-on time.
 * Old gates -> independent tempo -> notes(new increment), wire order preserved.
 * A pause makes no state/callback changes. Budget limits events + loop edges;
 * exhaustion is fail-stop/cancel, never a partial ISR silently resumed.
 * SLC_GATES is 32 source groups with explicit sidecars; legacy start counts
 * singleton layer gates. Group expiry selects held own IDs by channel/key.
 * Backend must guard native voice ownership; this clock never picks HW voices. */
int slc_step(struct slc_player *,uint32_t generation,unsigned event_budget,int paused);
#endif
