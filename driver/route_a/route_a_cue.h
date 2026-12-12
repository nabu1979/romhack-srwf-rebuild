#ifndef ROUTE_A_CUE_H
#define ROUTE_A_CUE_H
#include <stdint.h>

/* Route A PoC-A cue identification and ring polling arithmetic.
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
    uint16_t reserved;
    uint32_t seq_size;      /* bytes at 0x801a0008 */
    uint32_t seq_fnv1a;     /* FNV-1a 32 over those bytes */
    uint32_t payload_offset;/* .ras offset in the payload section */
    uint32_t payload_bytes;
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

/* Ring slot-entry polling via LSAX readback.
 *
 * There is no SPU current-address register (voice +12 is ENVX).
 * Instead, every slot's first block carries a loop-start flag, so
 * the hardware copies that block's address into LSAX when the
 * playhead enters the slot; the adapter polls LSAX each tick and
 * reports the entered slot index here.
 *
 * The ring's last block carries end+repeat.  When the last slot
 * is entered, the caller must rewrite LSAX to the ring start
 * (rewrite_repeat=1) before that slot ends, or the end jump
 * would repeat the last slot.  After the rewrite LSAX reads as
 * slot 0 while the playhead is still in the last slot, so the
 * lap is only confirmed when LSAX next shows slot >= 1; that
 * transition completes both the last slot and slot 0 (2 refills
 * for entered==1).  entered==0 readings while lap_pending are
 * ignored.
 *
 * Returns how many completed slots to refill now (the model's
 * next_slot order).  Assumes the playhead advanced less than one
 * full ring since the last sample; a longer stall repeats stale
 * ring data and the count is capped by the caller. */
struct ra_ring_poll {
    unsigned last_entered; /* slot LSAX last reported, 0 at start */
    int lap_pending;       /* LSAX rewritten, lap unconfirmed */
};
void ra_ring_poll_init(struct ra_ring_poll *p);
unsigned ra_ring_poll_update(struct ra_ring_poll *p, unsigned entered,
                             unsigned nslots, int *rewrite_repeat);
#endif
