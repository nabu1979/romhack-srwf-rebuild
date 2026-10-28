#ifndef SRWF_STREAM_PLAYER_H
#define SRWF_STREAM_PLAYER_H
#include "srwf_score_stream.h"
enum sfp_result { SFP_OK=0,SFP_MORE=1,SFP_INVALID=-1,SFP_STALE=-2,SFP_FULL=-3,SFP_CALLBACK=-4,SFP_OVERFLOW=-5 };
struct sfp_io {
 void *context;
 int (*on)(void *,uint32_t generation,uint32_t note_id,const struct sfsc_event *);
 void (*off)(void *,uint32_t generation,uint32_t note_id);
 int (*control)(void *,uint32_t generation,const struct sfsc_event *);
 /* Must retire only this track/generation, including partial on failures. */
 void (*cancel)(void *,uint32_t generation);
};
struct sfp_gate {uint32_t id,due;};
struct sfp_player {
 struct sfsc_stream stream;struct sfsc_cursor cursor,after,loop_cursor;
 struct sfsc_event next;struct sfp_io io;struct sfp_gate gates[24];
 uint64_t budget;
 uint32_t generation,id,tick,epoch,tempo,loops,active;
 uint8_t running,has_next;
};
void sfp_init(struct sfp_player *);
int sfp_start(struct sfp_player *,const struct sfsc_stream *,uint32_t initial_tempo,
              struct sfp_io,uint32_t *generation);
int sfp_stop(struct sfp_player *,uint32_t generation);
/* Elapsed microseconds, not a presumed game-frame duration. MORE retains the
 * elapsed budget: resume with elapsed_us=0. Each event/gate/loop costs one step.
 * Gate offs precede events at the same tick; event wire order is unchanged.
 * Loop carries active gates, tempo and backend controller state unchanged. */
int sfp_advance(struct sfp_player *,uint32_t generation,uint32_t elapsed_us,unsigned steps);
#endif
