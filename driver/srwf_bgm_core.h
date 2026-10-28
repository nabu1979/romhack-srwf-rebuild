#ifndef SRWF_BGM_CORE_H
#define SRWF_BGM_CORE_H
#include <stdint.h>
#include <stddef.h>

/* Host-tested staging core, NOT a game/SPU backend. The caller must establish
 * exclusive voice/RAM ownership with the original engine before integration.
 * Event/sample arrays must remain immutable and live until stop/end. */
enum bgm_op { BGM_ON=1, BGM_OFF, BGM_TEMPO, BGM_LOOP, BGM_END };
enum bgm_result { BGM_OK=0, BGM_MORE=1, BGM_INVALID=-1, BGM_STALE=-2,
                  BGM_OVERFLOW=-3, BGM_NO_VOICE=-4 };
struct bgm_sample { uint32_t address, bytes; };
struct bgm_event {
    uint32_t tick, arg; /* sample index / note id / tempo(us/quarter) / loop index */
    uint16_t note;     /* opaque note identity for ON */
    uint8_t op, reserved;
};
struct bgm_backend {
    void *context;
    int (*on)(void *, unsigned voice, uint16_t note, const struct bgm_sample *);
    void (*off)(void *, unsigned voice);
};
struct bgm_core {
    const struct bgm_event *events;
    const struct bgm_sample *samples;
    size_t count, sample_count, next;
    uint32_t owned, active, generation, tick, tempo, ppqn;
    uint64_t budget; /* microseconds * PPQN, carried exactly across calls */
    uint16_t notes[24];
    uint8_t running;
    struct bgm_backend io;
};
void bgm_init(struct bgm_core *c);
int bgm_start(struct bgm_core *c, const struct bgm_event *events, size_t count,
              const struct bgm_sample *samples, size_t sample_count,
              uint32_t ram_start, uint32_t ram_end, uint32_t owned_voices,
              uint32_t ppqn, uint32_t tempo, struct bgm_backend io,
              uint32_t *generation);
int bgm_advance(struct bgm_core *c, uint32_t generation, uint32_t elapsed_us,
                unsigned event_budget);
int bgm_stop(struct bgm_core *c, uint32_t generation);
#endif
