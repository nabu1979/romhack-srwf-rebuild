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
    /* Disc stream (kind 1): RAS2 geometry inside the single
     * RASALL.BIN container, known at build time so playback
     * can start on the head chunks while the header sector is
     * still being validated.  container_offset_sectors is the
     * sector offset of this track's RAS2 header within the
     * container file (native CD queue file ID 11 for every
     * track); the loader adds it to every chunk offset. */
    uint32_t container_offset_sectors;
    uint32_t file_sectors;
    uint32_t total_blocks;
    uint32_t intro_blocks;
    uint16_t pitch;
    uint16_t file_id;       /* native CD queue file ID (kind 1) */
    /* SS record number the native manager reports in its BGM
     * byte (control block +0x148) for this cue, or 0xffff if
     * unknown.  Measured TRIAL58: intermission archive48 ->
     * byte 52, dialogue archive49 -> byte 53, options
     * archive46 -> byte 50, matching the SS record each RAS2
     * was rendered from.  Used only to prefetch the head
     * before Play identifies the cue by SEQ hash; Play
     * adoption re-checks identity, so a wrong record can
     * waste a load but cannot play the wrong track. */
    uint16_t ss_record;
};

/* Global original/SS source toggle (docs/ROUTE_A_STREAMING_POC.md
 * sections 9 and 32).  ss_enabled=1 routes matched target cues to the SS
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

/* Options "sound" SS/PS switch (docs section 32): the effective
 * source is the global toggle only; there is no sound-test
 * audition override.  The resident syncs the toggle from the
 * game config flags word (*(0x801476d0)+0x14, fixed address
 * 0x8019ba68) bit4, formerly mono/stereo: bit4=0 selects SS,
 * bit4=1 selects PS (original), which is also the boot default
 * because the game initializes bit4=1.  Other bits belong to
 * other config items and are ignored here. */
int ra_ss_from_config_flags(uint32_t config_flags);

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

/* Ring-refill desync detection (TRIAL67).  Slot completion is
 * sensed by polling the SPU IRQ flag, a single latched bit:
 * if every poll context (audio tick, CD-drive entry, sync-read
 * wait) is stopped while the playhead crosses two or more slot
 * boundaries -- card access / screen generation with interrupts
 * masked is the suspected case -- the missed boundaries collapse
 * into the one latched flag, the re-armed boundary sits behind
 * the playhead, and refill then advances at most one slot per
 * ring lap while consumption is four: permanent stutter that no
 * later poll can repair, because the count itself was lost.
 * The tick estimate cannot restore the count either (ticks stop
 * with the poll contexts, and the measured tick supply runs
 * below nominal, so the estimate lags reality by a growing
 * amount).  What can be detected is the symptom: a healthy
 * stream hits the IRQ flag every slot (19.5 ticks at pitch
 * 0x1000, fewer when tick supply drops), so no hit for
 * timeout_ticks -- set well above one slot interval and below
 * one ring lap -- means the armed boundary was passed unseen.
 * The caller then re-syncs by re-keying the stream from the
 * last known played position (a short repeat of the segment
 * since then) instead of stuttering for the rest of the track.
 * hits == 0 is excluded: a flag that never fired is the
 * watchdog's dead-IRQ fallback case, not a lost boundary. */
int ra_refill_desynced(uint32_t now_tick, uint32_t last_hit_tick,
                       uint32_t hits, uint32_t timeout_ticks);

/* Rate-invariant desync evidence (TRIAL69).  The TRIAL67 fixed
 * 56-tick timeout assumed the audio tick runs at a nominal
 * 60Hz against audio time in every scene.  It does not: tick
 * supply varies by scene and emulator loading fast-forward,
 * so the same threshold that recovered a true lost boundary
 * at the boot options / intermission entrance false-fired in
 * dialogue / battle / map-title scenes, and the TRIAL68
 * advance turned each false fire into an audible skip
 * forward ("fast-forward" / instability that moves scene to
 * scene).  A long hit interval is ambiguous on its own: it
 * is either several slots collapsed by a polling stop, or
 * one slot measured with a faster tick.  The next interval
 * disambiguates: a second long interval of similar length
 * (bounded, so a ring-lap cadence cannot masquerade as a
 * rate change) means the tick rate changed and the interval
 * estimate adapts; a nominal or ring-lap interval after a
 * long one confirms lost boundaries and only then re-syncs.
 * No hit at all for threshold + window also re-syncs.
 * Thresholds scale with the measured interval estimate, so
 * detection is invariant to tick rate within the estimate
 * clamp (8..60 ticks/slot, ~0.33x..3x nominal).  Pure,
 * host-tested. */
enum ra_desync_state {
    RA_DESYNC_NORMAL = 0,
    RA_DESYNC_SUSPECT, /* gap past threshold, no hit yet */
    RA_DESYNC_CONFIRM  /* long interval seen, awaiting next */
};
enum ra_desync_action {
    RA_DESYNC_NONE = 0,
    RA_DESYNC_RESYNC
};
struct ra_desync {
    int state;
    uint32_t interval_x16;     /* measured ticks/slot x16 */
    uint32_t suspect_interval; /* long interval under test */
};
void ra_desync_init(struct ra_desync *d, uint32_t nominal_x16);
/* Feed one IRQ flag hit; interval_ticks is ticks since the
 * previous hit (or key-on), hits includes this hit. */
enum ra_desync_action ra_desync_on_hit(struct ra_desync *d,
                                       uint32_t interval_ticks,
                                       uint32_t hits);
/* Feed the current gap since the last hit (tick context). */
enum ra_desync_action ra_desync_on_gap(struct ra_desync *d,
                                       uint32_t gap_ticks,
                                       uint32_t hits);

/* How far the re-sync resume position should advance past the
 * last refill-completed slot (TRIAL68).  TRIAL67 resumed from
 * abs_played itself, so every re-sync repeated the segment
 * since the last counted boundary -- up to the 56-tick timeout
 * (~0.93s) plus however long polling was stopped.  Once is a
 * short repeat that beats permanent stutter (the No.3 /
 * intermission-entry recovery), but in scenes where polling
 * stops repeatedly -- battle animation with voice/SE loads,
 * map generation at the title -- the repeats themselves are
 * the instability.  The playhead kept moving during the gap,
 * so resume near where it actually is: gap_ticks divided by
 * the measured ticks-per-slot interval (x16 fixed point,
 * tracked from healthy hit cadence by the caller), rounded,
 * capped at max_slots (ring slots - 1, so the resume fill
 * stays within source already copied once and never crosses
 * the loader frontier).  If ticks froze while polling was
 * stopped, the gap understates the stop and some repeat
 * remains, but never more than TRIAL67.  Pure, host-tested. */
unsigned ra_resync_advance_slots(uint32_t gap_ticks,
                                 uint32_t interval_x16,
                                 unsigned max_slots);

/* Refill-ahead guard.  The IRQ flag is a single latched bit
 * with no voice identity: a hit that did not come from the
 * streaming pair crossing the armed slot boundary (another
 * voice reading through the armed SPU address is the
 * suspected source) is indistinguishable from a real slot
 * completion, and each such extra hit advances refill one
 * slot ahead of the playhead.  Once refill laps the
 * playhead it overwrites the slot currently playing with
 * source one ring lap (8 slots, ~2.6s) in the future, which
 * then plays again at its proper position -- a fixed-place
 * doubling (F No.3, measured: 6-slot windows every 40 slots
 * whose waveform matches source +2.601s).  The tick count
 * bounds how many slots can really have completed since
 * key-on: ticks / measured ticks-per-slot.  Refill must
 * never pass that bound; extra pending refills are deferred
 * until the tick estimate catches up, which leaves refill
 * at most one slot behind the playhead (harmless in an
 * 8-slot ring) instead of ahead of it.  Pure, host-tested. */
uint32_t ra_refill_allowed_slots(uint32_t ticks,
                                 uint32_t interval_x16);

/* Sensor-voice playhead bound.  The tick guard above is only
 * as good as its interval estimate, and that estimate is
 * measured from the very hits it is meant to police: extra
 * hits shorten the measured interval (F options/sound-test
 * estimate settled at 16 ticks/slot against 19.5 nominal),
 * which raises the allowance by the same factor, and a
 * slower tick supply in another environment lowers the
 * measured interval further -- the guard then never binds
 * and the doubling returns.  No tick-derived bound can
 * separate "tick runs slow" from "hits are extra".
 *
 * Instead a third, muted voice plays a silent sample whose
 * blocks carry loop-start flags at slot boundaries, at
 * pitch = track pitch / 64 with 8 blocks per slot, keyed on
 * together with the streaming pair.  Hardware copies the
 * current block address into LSAX at each loop-start flag,
 * so LSAX readback names the slot the sensor -- and, at the
 * same pitch ratio, the playhead -- has entered.  Refill is
 * capped at base + that index: completed slots by
 * construction, independent of tick rate, hit cadence and
 * which other voice read through the armed IRQ address.
 * The sample is 64 slots; the caller re-keys the sensor
 * before its end and folds the index into base, so the
 * bound only ever lags the playhead by the re-key poll
 * delay (safe direction in an 8-slot ring).
 *
 * ra_sensor_slot_index maps an LSAX readback to a slot
 * index in [0, slots), or -1 when the readback is outside
 * the sensor sample (latch semantics differ, allocation
 * moved, voice stolen): the caller then keeps its last
 * index and the watchdog falls back to the tick guard.
 * Pure, host-tested. */
int ra_sensor_slot_index(uint32_t lsax, uint32_t sensor_addr,
                         uint32_t slot_bytes, uint32_t slots);

/* Sensor sample wrap fold.  The caller re-keys at slot 60,
 * but that relies on polls keeping up: if every poll context
 * stalls for at least the remaining slots (about 1.3 s from
 * slot 60, e.g. card access), the sensor reaches the sample
 * end, whose last block is end+repeat, and LSAX wraps to a
 * small index.  Read naively, the completed bound then
 * regresses by up to the full sample length and refill
 * stalls behind it (underrun direction) until the sensor
 * climbs back.  An index smaller than the previous index is
 * a wrap: the caller folds one whole sample (slots) into
 * its base, so the bound stays monotonic.  A stall spanning
 * a whole sample or more is indistinguishable from no wrap
 * in LSAX alone and stays undetected.  The re-key path is
 * not a wrap: it resets the caller's stored index to 0
 * itself, so the next readback is never below it.  Returns
 * the number of slots to fold into the base (slots on a
 * wrap, else 0).  Pure, host-tested. */
unsigned ra_sensor_wrap_fold(unsigned prev_index, int idx,
                             uint32_t slots);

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
