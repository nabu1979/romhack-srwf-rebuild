/* Final counterpart of F's accepted card-info gate, song-start clock and
 * cooperative VSync service. Keep these independent of battle-skip display.
 * Native addresses are checked by the Final builder, never a global delta. */
#include <stdint.h>
#include "common_runtime.h"
#include "song_clock.h"
extern struct srmt_queue srwf_main_ticks;
extern int f_native_enter(void);
extern void f_native_leave(void), srwf_main_tick_drain(void);
volatile uint32_t final_card_gate[2];
volatile uint32_t final_song_ticks[4];
volatile uint32_t final_main_yield[5];
static struct srsc_start song_start;

void final_card_music_step(void) {
    uint32_t state = *(volatile uint32_t *)0x80147834u;
    ++final_card_gate[0];
    if (state == 1 || state == 3) { ++final_card_gate[1]; return; }
    srwf_layer_tick_dispatch();
}
int final_song_set_bound(int bound) {
    int result = lpr_set_bound(bound);
    srsc_bound(&song_start, bound, result);
    if (bound && result == 0) ++final_song_ticks[3];
    return result;
}
int final_song_tick_take(struct srmt_queue *q) {
    uint32_t skipped, delta = q->posted - q->taken;
    int ready = srsc_take(q, &song_start, &skipped);
    struct lpr_diagnostics *status = (struct lpr_diagnostics *)lpr_status();
    ++final_song_ticks[0];
    if (delta > final_song_ticks[2]) final_song_ticks[2] = delta;
    final_song_ticks[1] += skipped;
    if (skipped && status->initialized) {
        uint32_t ticks = status->ticks;
        status->at_sample += 735u * skipped;
        status->ticks = skipped > UINT32_MAX - ticks ? UINT32_MAX : ticks + skipped;
    }
    return ready;
}
__attribute__((naked)) int final_wait_native(int mode) {
    __asm__ volatile(".set noreorder\n"
                     "lui $v0,0x8013\n"
                     "lw $v0,-148($v0)\n"
                     "j 0x80107748\n"
                     "nop\n");
}
int final_main_wait(int mode) {
    uint32_t frame = *(volatile uint32_t *)0x801310a4u;
    const struct lpr_diagnostics *status = lpr_status();
    if (!final_main_yield[3] && frame != final_main_yield[4] &&
        status->initialized == 1 && status->bound == 1 &&
        !status->busy && !status->fault) {
        int cookie = f_native_enter();
        if (cookie == 1) {
            uint32_t debt = srwf_main_ticks.posted - srwf_main_ticks.taken;
            final_main_yield[3] = 1;
            final_main_yield[4] = frame;
            if (debt > final_main_yield[2]) final_main_yield[2] = debt;
            f_native_leave();
            ++final_main_yield[0];
            srwf_main_tick_drain();
            final_main_yield[3] = 0;
        } else ++final_main_yield[1];
    }
    return final_wait_native(mode);
}
