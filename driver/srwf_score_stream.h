#ifndef SRWF_SCORE_STREAM_H
#define SRWF_SCORE_STREAM_H
#include <stdint.h>
/* SFSC v1 transport decoder. No scheduling, callbacks or hardware access.
 * Data must remain immutable/alive. Cursor is pointer-free and serializable;
 * restore it only against the same validated stream/generation. */
enum sfsc_result { SFSC_ERROR=-1, SFSC_END=0, SFSC_EVENT=1 };
enum sfsc_kind { SFSC_NOTE=1, SFSC_CONTROLLER=2, SFSC_PROGRAM=3, SFSC_BEND=4, SFSC_TEMPO=5 };
struct sfsc_cursor { uint32_t offset, index, tick; };
struct sfsc_stream {
 const uint8_t *data; uint32_t size, ppqn, loop_start, end_tick, count;
 uint16_t programs, samples;
};
struct sfsc_event {
 uint32_t tick, duration, tempo; int32_t bend;
 uint16_t pitch;
 uint8_t kind, channel, key, velocity, program, sample, controller, value;
};
/* loop_start==UINT32_MAX means no loop. A loop must have start<end.
 * Caller supplies resolved program/sample table bounds, each 1..128/256.
 * Open validates the WHOLE stream before exposing it. */
int sfsc_open(struct sfsc_stream *, const uint8_t *, uint32_t,
              uint16_t programs, uint16_t samples);
void sfsc_begin(struct sfsc_cursor *);
/* Error leaves cursor and output unchanged; success preserves wire order.
 * Snapshot before next() to retain a cursor at a loop's first event.
 * Copying a cursor does NOT reset controller/tempo/held-note runtime state. */
int sfsc_next(const struct sfsc_stream *, struct sfsc_cursor *, struct sfsc_event *);
#endif
