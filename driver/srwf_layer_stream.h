#ifndef SRWF_LAYER_STREAM_H
#define SRWF_LAYER_STREAM_H
#include <stdint.h>
/* Isolated SFSC v2 decoder. Not scheduled or connected to hardware.
 * Caller owns immutable data and region table for the stream's entire lifetime.
 * Open validates every event before publishing the stream. Do not construct or
 * modify stream fields manually. Cursors may only be restored to that same
 * stream/generation; restoring one does not reset musical or voice state. */
enum sfl_result { SFL_ERROR=-1, SFL_END=0, SFL_EVENT=1 };
enum sfl_kind { SFL_NOTE=1, SFL_CONTROLLER=2, SFL_PROGRAM=3,
                SFL_BEND=4, SFL_TEMPO=5 };
struct sfl_region { uint8_t program, sample; };
struct sfl_cursor { uint32_t offset, index, tick; };
struct sfl_stream {
 const uint8_t *data;
 const struct sfl_region *regions;
 uint32_t size, ppqn, loop_start, end_tick, count, region_count;
 uint16_t programs, samples;
};
struct sfl_event {
 uint32_t tick, duration, tempo;
 uint16_t pitch, region;
 uint8_t kind, channel, key, velocity, program, sample, controller, value;
};
/* region_count 1..65536; programs 1..128; samples 1..256.
 * A note's region must agree with its program and sample. A raw program event
 * is 0..127 independently of the profile, matching source diagnostic semantics.
 * Bend is the original unsigned 7-bit value, not a PS1 bend conversion.
 * loop_start==UINT32_MAX denotes no loop. Version 1 is rejected.
 * Error leaves out unchanged. Success is zero. */
int sfl_open(struct sfl_stream *out, const uint8_t *data, uint32_t size,
             uint16_t programs, uint16_t samples,
             const struct sfl_region *regions, uint32_t region_count);
void sfl_begin(struct sfl_cursor *cursor);
/* Error and end leave cursor/event unchanged. Equal-tick wire order is kept. */
int sfl_next(const struct sfl_stream *stream, struct sfl_cursor *cursor,
             struct sfl_event *event);
#endif
