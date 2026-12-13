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

/* Short-circuit decision for the native BGM manager sequence
 * (section 22/23): at cmd0 the manager names the cue (BGM
 * number, mapped through the native cue->archive table by the
 * caller).  Returns the cfg index to stream when the archive
 * is a kind-1 target AND the effective source (global toggle,
 * or sound-test override while active) is SS; -1 otherwise, in
 * which case the native archive/SEQ/VAB sequence runs
 * untouched.  The decision is latched at cmd0 for the whole
 * sequence: flipping either switch mid-sequence takes effect
 * at the next cue request, matching the Play-time rule. */
int ra_sc_decide(const struct ra_track_cfg *cfg, unsigned count,
                 unsigned bgm, unsigned archive, int ss_effective);

/* Manager command-ring dequeue arithmetic (section 24).  The
 * ring is 64 command words at CONTROL+0x18; the head pointer
 * (CONTROL+0x14) advances by 4 and wraps to the ring base when
 * it reaches CONTROL+0x118 -- the ADDRESS one past the last
 * slot, as every native handler computes it (addiu $v1,$s0,
 * 0x118; bne head+4,$v1).  TRIAL07 compared against the word
 * STORED at CONTROL+0x118 (the last ring slot's command word),
 * so a resident dequeue at the ring end would not wrap and the
 * head would walk into the manager fields behind the ring.
 * Pure form for host tests: given head/base/end addresses,
 * return the next head. */
uint32_t ra_mgr_dequeue_next(uint32_t head, uint32_t base,
                             uint32_t end);

/* Short-circuit cmd1 wait bound (section 24).  cmd1 retries
 * every frame until fade-out completes (<=127 frames) and the
 * RAS2 head is resident (5 CD steps once issued).  The first
 * cue after boot is a target track (archive 45, No.1), so a
 * head load starved by boot/title CD work blocks the manager
 * queue -- and with it whatever game progress waits on the
 * sequence -- for as long as the starvation lasts; TRIAL07
 * never showed the title menu.  The wait is therefore bounded:
 * past RA_SC_WAIT_LIMIT frames cmd1 abandons the short-circuit
 * and queues the native archive load it skipped, converting
 * back to the native sequence.  240 frames (4s nominal) is
 * above the fade maximum plus head transfer with margin, so a
 * healthy switch never escapes. */
#define RA_SC_WAIT_LIMIT 240u
int ra_sc_wait_expired(unsigned wait_frames);

/* Synchronous-read veneer drive condition (section 24).  The
 * veneer drives the native CD driver directly only while our
 * own chunk is in flight, plus the one extra step that flips
 * the driver from state 3 back to state 2 once the queue is
 * empty (pending 0), because the native synchronous read
 * refuses unless state is 2 and our chunk is what left it at
 * 3.  TRIAL07 drove until state 2 unconditionally, which also
 * drives through unrelated native queue work (and XA state)
 * that happened to be pending behind our chunk, from an
 * arbitrary main-loop context.  Once our slot settles and
 * native work remains, state 3 is native behaviour and the
 * veneer stops. */
int ra_sync_should_drive(int slot_active, unsigned driver_state,
                         unsigned pending);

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
#endif
