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
struct slc_gate { uint32_t id; int32_t remaining_q8; uint8_t active; };
struct slc_player {
 struct sfl_stream first,steady;
 struct sfl_cursor cursor;
 struct sfl_event next;
 struct srwf_source_tempo tempo;
 struct slc_io io;
 struct slc_gate gates[SLC_GATES];
 uint32_t magic,generation,id,loops,last_tick;
 int32_t remaining_q8;
 uint8_t running,in_steady,boundary;
};
/* Once on a fresh unbound object. Do not erase live ownership. */
void slc_init(struct slc_player *);
/* Paired looping streams only; no embedded tempo or empty stream. Streams,
 * region tables and tempo segments must stay immutable/alive. initial_note_q8
 * is an explicit countdown snapshot until FIRST EVENT, not startup inference.
 * initial_id must be >= prior clock ID and any backend last_note watermark.
 * Failed validation preserves current running session and generation_out. */
int slc_start(struct slc_player *,const struct sfl_stream *first,
 const struct sfl_stream *steady,const struct srwf_source_tempo *,
 uint32_t initial_note_q8,uint32_t initial_id,struct slc_io,uint32_t *generation_out);
int slc_stop(struct slc_player *,uint32_t generation);
/* One eligible source update, NOT elapsed time or SCSP key-on time.
 * Old gates -> independent tempo -> notes(new increment), wire order preserved.
 * A pause makes no state/callback changes. Budget limits events + loop edges;
 * exhaustion is fail-stop/cancel, never a partial ISR silently resumed.
 * SLC_GATES is expanded layer capacity, not original 32 grouped gate semantics.
 * Backend must guard native voice ownership; this clock never picks HW voices. */
int slc_step(struct slc_player *,uint32_t generation,unsigned event_budget,int paused);
#endif
