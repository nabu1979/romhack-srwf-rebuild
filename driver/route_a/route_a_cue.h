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

/* Ring polling: given the playhead block position inside the ring
 * (0..ring_blocks-1) and the previous sampled position, return how
 * many whole slots completed since, updating *carry_blocks (blocks
 * into the current slot).  Assumes the playhead advanced less than
 * one full ring since the last sample (tick 16.7ms vs ring >=1.3s).
 */
unsigned ra_poll_slots(uint32_t pos_blocks, uint32_t *last_pos,
                       uint32_t *carry_blocks, uint32_t ring_blocks,
                       uint32_t slot_blocks);
/* Blocks the playhead is into the slot that next_slot indexes, for
 * pause refinement; returns slot_blocks if pos is outside that slot
 * (caller then keeps slot granularity). */
uint32_t ra_poll_offset_in_slot(uint32_t pos_blocks, uint32_t next_slot,
                                uint32_t ring_blocks, uint32_t slot_blocks);
#endif
