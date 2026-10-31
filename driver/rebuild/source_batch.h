#ifndef SRWF_REBUILD_SOURCE_BATCH_H
#define SRWF_REBUILD_SOURCE_BATCH_H
#include "srwf_layer_clock.h"
struct srb_work {uint32_t skipped_steps, full_steps;};
/* One 60 Hz callback, at most nine source ticks. Clock must have been started
 * by slc_start_source with immutable data. Calls are serialized; callbacks
 * must not mutate clock/data. No hardware I/O or allocation. Boundary steps
 * use the reference semantics; strictly quiet spans use arithmetic advancement.
 * Work counters are optional diagnostics, not timing measurements. */
int srb_advance(struct slc_player *,uint32_t generation,unsigned steps,
                unsigned event_budget,int paused,struct srb_work *);
#endif
