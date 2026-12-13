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
uint32_t ra_fnv1a_update(uint32_t hash, const uint8_t *data,
                         uint32_t bytes);
/* Index into cfg, or -1.  seq_size is the measured size in RAM. */
int ra_cue_match(const struct ra_track_cfg *cfg, unsigned count,
                 const uint8_t *seq, uint32_t seq_size);

/* Incremental SEQ scan for tick-side track-change detection.
 *
 * Hashing a whole SEQ (12-14KiB for the PoC tracks) inside the
 * audio tick costs ~20 cycles/byte (byte loop with a multiply),
 * i.e. ~8.6ms of a 16.7ms frame at 33.868MHz -- every tick,
 * for as long as a stream plays.  TRIAL04 did exactly that and
 * the sound test stopped accepting input once a track started
 * (the tick is callback/interrupt context; a handler that long
 * starves the main loop that polls the pad).  The scan instead
 * hashes at most `budget` bytes per call (~0.6ms at 1024), so
 * a full identification takes ceil(size/budget) ticks
 * (~0.23s for 14KiB) and repeats.  A buffer swapped mid-scan
 * yields a hash matching nothing; the next cycle identifies
 * the new SEQ.  A size change restarts the scan. */
struct ra_seq_scan {
    uint32_t pos;  /* bytes hashed so far in this cycle */
    uint32_t size; /* SEQ size this cycle is hashing */
    uint32_t hash; /* running FNV-1a */
};
void ra_seq_scan_reset(struct ra_seq_scan *s);
/* Hash up to budget more bytes of seq[0..seq_size).  Returns
 * the matched cfg index when a cycle completes with a match,
 * -1 when a cycle completes with no match, -2 while a cycle
 * is still in progress. */
int ra_seq_scan_step(struct ra_seq_scan *s,
                     const struct ra_track_cfg *cfg, unsigned count,
                     const uint8_t *seq, uint32_t seq_size,
                     uint32_t budget);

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

/* Unidentified-Play watch (TRIAL10 switch diagnosis).  A track
 * change away from a playing stream can reach Play before the
 * new SEQ has landed in the buffer (buffer invalid or still the
 * previous SEQ), so Play classifies it native, stops the stream,
 * and the native SEQ then plays -- silently, because the fade
 * left master volume at 0 and nothing re-keys the stream.  The
 * tick-side SEQ scan cannot catch it either: it only runs while
 * a stream is playing, which the native branch just stopped.
 * The watch snapshots the buffer identity at that Play and, for
 * a bounded window, waits for the buffer to change: a changed
 * buffer holding a target cue is followed as a stream; a
 * changed buffer holding anything else is a genuine native cue
 * and clears the watch; an unchanged buffer keeps waiting (the
 * previous target SEQ still sitting there must not restart it).
 * Pure decision, host-tested; the resident owns the state. */
enum ra_watch_decision {
    RA_WATCH_WAIT = 0,   /* buffer unchanged, keep watching */
    RA_WATCH_FOLLOW = 1, /* changed to a target cue: stream it */
    RA_WATCH_CLEAR = 2   /* changed to native, or window expired */
};
enum ra_watch_decision ra_watch_decide(uint32_t snap_size,
                                       uint32_t snap_hash,
                                       uint32_t cur_size,
                                       uint32_t cur_hash,
                                       int cur_idx, int expired);
/* Stream fade gain (0..256) following the native manager's
 * crescendo/decrescendo.  Those calls move only the native SEQ
 * volume; without this the stream plays at full volume through
 * the whole fade-out (cmd5, up to 127 frames) and is cut by the
 * stop hook, so the previous SS track is heard at full volume
 * at the head of the next cue -- and the sound-test stop button,
 * which only enqueues the fade-out, never silences it at all.
 * Pure helpers, host-tested; the resident owns the state and
 * advances the gain once per audio tick. */
/* Exact-duration ramp: gain after `elapsed` of `frames` ticks,
 * linearly from `from` to `target`.  A fixed integer step rounded
 * up (256/127 -> 3) finished a 127-frame fade in 86 ticks
 * (~1.43s at 60Hz instead of the native 2.12s), which the user
 * heard as no fade-out at all; interpolating over the full frame
 * count keeps the stream fade the same length as the native one. */
static inline unsigned ra_fade_gain_at(unsigned from, unsigned target,
                                       unsigned frames, unsigned elapsed)
{
    unsigned dist;
    if (!frames || elapsed >= frames) return target;
    if (from > target) {
        dist = from - target;
        return from - (dist * elapsed) / frames;
    }
    dist = target - from;
    return from + (dist * elapsed) / frames;
}
#endif
