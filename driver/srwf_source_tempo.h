#ifndef SRWF_SOURCE_TEMPO_H
#define SRWF_SOURCE_TEMPO_H
#include <stdint.h>
/* ISOLATED normal-mode state fixture. Not connected to production playback.
 * Table is caller-owned and must remain immutable/alive for the state's life.
 * No note-loop reset, hardware, clock, voice, pause or override behavior. */
struct srwf_source_tempo_segment { uint32_t duration_ticks, tempo; };
struct srwf_source_tempo {
 const struct srwf_source_tempo_segment *segments;
 uint32_t count, ppqn, loop_index, current_index, remaining_q8, increment_q8;
};
struct srwf_source_tempo_result {
 uint32_t transition, segment, decrement_q8;
 uint32_t note_path_increment_q8, remaining_q8;
};
/* Explicit snapshot: no default or inferred startup phase. Zero duration is
 * valid; duration<<8 overflow is refused. Non-loop exhaustion is not modeled.
 * All functions return 0 on success, -1 on invalid input. Error is atomic. */
int srwf_source_tempo_init(struct srwf_source_tempo *,
 const struct srwf_source_tempo_segment *, uint32_t count, uint32_t ppqn,
 uint32_t loop_index, uint32_t current_index, uint32_t remaining_q8);
/* One eligible source update call, not necessarily one timer interrupt.
 * State/output must be distinct valid objects; state must be initialized. */
int srwf_source_tempo_step(struct srwf_source_tempo *,
 struct srwf_source_tempo_result *);
#endif
