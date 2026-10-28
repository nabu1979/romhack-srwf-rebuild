#include "srwf_source_tempo.h"

static int get_increment(uint32_t tempo, uint32_t ppqn, uint32_t *out) {
 uint32_t quotient, result;
 if (ppqn < 24 || ppqn > 960 || tempo < 200000 || tempo > 1500000) return -1;
 quotient = tempo / ppqn;
 if (!quotient || quotient > 65535) return -1;
 result = 512000u / quotient;
 if (!result || result > 65535) return -1;
 *out = result;
 return 0;
}
static int segment_ok(const struct srwf_source_tempo_segment *s,
 uint32_t ppqn, uint32_t *increment) {
 if (s->duration_ticks > (UINT32_MAX >> 8)) return -1;
 return get_increment(s->tempo, ppqn, increment);
}
int srwf_source_tempo_init(struct srwf_source_tempo *state,
 const struct srwf_source_tempo_segment *segments, uint32_t count,
 uint32_t ppqn, uint32_t loop_index, uint32_t current_index, uint32_t remaining_q8) {
 struct srwf_source_tempo next;
 uint32_t i, inc = 0;
 if (!state || !segments || !count || count > UINT32_MAX / sizeof(*segments) ||
     loop_index >= count || current_index >= count)
  return -1;
 for (i = 0; i < count; ++i)
  if (segment_ok(&segments[i], ppqn, &inc)) return -1;
 if (get_increment(segments[current_index].tempo, ppqn, &inc)) return -1;
 next.segments = segments; next.count = count; next.ppqn = ppqn;
 next.loop_index = loop_index; next.current_index = current_index;
 next.remaining_q8 = remaining_q8; next.increment_q8 = inc;
 *state = next;
 return 0;
}
int srwf_source_tempo_step(struct srwf_source_tempo *state,
 struct srwf_source_tempo_result *out) {
 struct srwf_source_tempo next;
 struct srwf_source_tempo_result result;
 uint32_t inc;
 if (!state || !out || !state->segments || !state->count || state->count > UINT32_MAX / sizeof(*state->segments) ||
     state->loop_index >= state->count || state->current_index >= state->count)
  return -1;
 if (segment_ok(&state->segments[state->current_index], state->ppqn, &inc) ||
     inc != state->increment_q8) return -1;
 next = *state;
 result.transition = next.remaining_q8 < inc;
 result.decrement_q8 = inc;
 next.remaining_q8 -= inc; /* Native unsigned borrow: equality is NOT transition. */
 if (result.transition) {
  next.current_index = next.current_index == next.count - 1 ?
                       next.loop_index : next.current_index + 1;
  if (segment_ok(&next.segments[next.current_index], next.ppqn, &inc)) return -1;
  next.remaining_q8 = next.segments[next.current_index].duration_ticks << 8;
  next.increment_q8 = inc; /* Discard underflow. Do not consume another segment. */
 }
 result.segment = next.current_index;
 result.note_path_increment_q8 = next.increment_q8;
 result.remaining_q8 = next.remaining_q8;
 *state = next;
 *out = result;
 return 0;
}
