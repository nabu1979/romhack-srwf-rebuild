#ifndef ROUTE_A_CUE_H
#define ROUTE_A_CUE_H
#include <stdint.h>

/* Route A PoC-A cue identification and tick scheduling arithmetic.
 *
 * The native Play hook (0x800573e0) receives (owner, mode, loops) with
 * no cue number.  Before it, the game loads the archive entry's
 * SEQ+VH region at 0x801a0000 (SEQ at +8, entry word0 = VH offset,
 * so SEQ size = word0 - 8) and calls SsSeqOpen on 0x801a0008
 * (docs/PS1_SOUND_CONTRACT.md).  A target track is therefore
 * identified by SEQ size + FNV-1a hash of the SEQ bytes, computed at
 * build time from the private archive; no original bytes are stored
 * in the resident, only size and hash.  SEQ headers alone are not
 * unique across archive entries (measured: 59 unique 28-byte heads
 * over 76 non-empty entries), hence the full-SEQ hash.
 */

struct ra_track_cfg {
    uint16_t archive_index; /* F_BGM.BIN entry, for reporting */
    uint16_t kind;          /* 0 = RAS1 payload, 1 = RAS2 disc stream */
    uint32_t seq_size;      /* bytes at 0x801a0008 */
    uint32_t seq_fnv1a;     /* FNV-1a 32 over those bytes */
    uint32_t payload_offset;/* .ras offset in the payload section */
    uint32_t payload_bytes;
    /* Disc stream (kind 1): RAS2 file geometry, known at build
     * time so playback can start on the head chunks while the
     * header sector is still being validated. */
    uint32_t disc_lba;
    uint32_t file_sectors;
    uint32_t total_blocks;
    uint32_t intro_blocks;
    uint16_t pitch;
    uint16_t file_id;       /* native CD queue file ID (kind 1) */
};

/* Global original/SS source toggle (docs/ROUTE_A_STREAMING_POC.md
 * section 9).  ss_enabled=1 routes matched target cues to the SS
 * stream; 0 passes every cue, matched or not, to the native API.
 * The decision is taken only at Play time, so flipping the toggle
 * while a track plays never stops or restarts the current track:
 * it takes effect at the next Play.  Unmatched cues (including the
 * 14 native-only slots) are native regardless of the toggle. */
struct ra_source_toggle {
    int ss_enabled;
    unsigned switches; /* effective flips, for diagnostics */
};
void ra_toggle_init(struct ra_source_toggle *t, int ss_default);
/* Set the toggle; returns 1 if the value changed. */
int ra_toggle_set(struct ra_source_toggle *t, int ss_enabled);
/* 1 = stream this cue as SS, 0 = native Play. */
int ra_toggle_route_ss(const struct ra_source_toggle *t, int cue_matched);

/* Sound-test audition override (section 9, added decision): a
 * separate variable from the global (options-screen) toggle.  On
 * entering the sound test it is initialized from the global value;
 * flips inside the screen never touch the global; on exit it is
 * discarded, so the next entry again starts from the global value
 * (predictability over remembering the last audition choice).
 * While active it takes priority over the global at Play time. */
struct ra_source_override {
    int active;
    int ss_enabled;
    unsigned enters; /* entries, for diagnostics */
};
void ra_override_init(struct ra_source_override *o);
/* Enter: activate, inheriting the current global value. */
void ra_override_enter(struct ra_source_override *o, int global_ss);
/* Exit: deactivate and discard the audition choice. */
void ra_override_exit(struct ra_source_override *o);
/* Flip inside the screen; no-op (returns 0) while inactive, so a
 * stray call outside the sound test cannot arm the override. */
int ra_override_set(struct ra_source_override *o, int ss_enabled);
/* Effective Play decision: override if active, else global. */
int ra_route_ss_effective(const struct ra_source_toggle *global,
                          const struct ra_source_override *override_,
                          int cue_matched);

uint32_t ra_fnv1a(const uint8_t *data, uint32_t bytes);
/* Index into cfg, or -1.  seq_size is the measured size in RAM. */
int ra_cue_match(const struct ra_track_cfg *cfg, unsigned count,
                 const uint8_t *seq, uint32_t seq_size);

/* Deterministic tick scheduler for ring refill.
 *
 * There is no SPU current-address register (voice +12 is ENVX),
 * and LSAX readback cannot drive refill either: writing LSAX
 * latches it against loop-start updates until the next key-on
 * (PSXSPX SPU chapter; DuckStation spu.cpp ignore_loop_address),
 * so the TRIAL03 scheme -- loop-start flag per slot, rewrite
 * LSAX to the ring start while the last slot plays -- senses
 * exactly one lap and then goes blind.  Refill is therefore
 * driven by counting audio ticks: the native tick
 * (SsSeqCalledTbyT tail) runs at a nominal 60Hz
 * (SsSetTickMode(1), docs/PS1_SOUND_CONTRACT.md), and the SPU
 * consumes 44100 * pitch / 4096 samples per second, i.e.
 * pitch * 735 / 4096 samples per tick.  A rational accumulator
 * converts ticks to completed ring slots with no drift against
 * that nominal rate.
 *
 * Error budget: if the true tick rate is NTSC VBlank 59.940Hz
 * instead of 60.000Hz, the estimate lags reality by 0.735
 * samples/tick at pitch 0x1000 (44 samples/s); a refill deadline
 * is three slots (43008 samples) after slot completion, so the
 * lag reaches the deadline only after ~977s of continuous play.
 * Estimating at the VBlank rate instead would run ahead of a
 * true 60.000Hz tick and overwrite a still-playing slot tail,
 * which is worse, so the nominal 60Hz rate is used.  Dropped
 * ticks (reentrancy bypass) lag the estimate the same way and
 * are absorbed by the same three-slot slack; burst consumption
 * of posted ticks still counts every tick exactly once.
 * Pause stops the playhead (key-off) and the caller stops
 * feeding ticks; resume re-keys and re-initializes the
 * scheduler, so pause duration never enters the estimate. */
struct ra_tick_sched {
    uint32_t slot_blocks; /* blocks per ring slot */
    uint32_t pitch;       /* SPU pitch register value */
    uint32_t acc;         /* sample numerator remainder, < denom */
    uint32_t ticks;       /* ticks fed since init, for diagnostics */
    uint32_t slots_done;  /* estimated completed slots since init */
};
void ra_tick_sched_init(struct ra_tick_sched *s, uint32_t slot_blocks,
                        uint16_t pitch);
/* Feed one audio tick; returns how many ring slots the estimate
 * says completed on this tick (0 or 1 at PoC geometry). */
unsigned ra_tick_sched_update(struct ra_tick_sched *s);
#endif
