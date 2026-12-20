/* Route A PoC-A resident adapter (F Final / SLPS_019.24).
 *
 * Replaces the score resident for this PoC: target tracks (config
 * table, identified by SEQ size+FNV-1a at the native SEQ buffer)
 * stream from the single RASALL.BIN container on disc (native CD
 * queue file ID 11, per-track sector offset in the config table)
 * through two reserved SPU voices and a 64KiB SPU-RAM ring;
 * every other cue is passed through to the native API unchanged.  Native archive, index
 * and VAB handling are untouched (archive_policy preserved-native),
 * so loader failure still falls back to the original EXE.
 *
 * Native addresses (docs/PS1_SOUND_CONTRACT.md, final-address
 * bindings, Flush/allocator disassembly 2026-12-12):
 *   SEQ buffer 0x801a0000 (SEQ at +8), SEQ context table 0x8015b0f8,
 *   control block 0x80154828 (volume +0x144/+0x146),
 *   voice records 0x801500b8 stride 54 (state +29, callbacks +30/+42),
 *   voice count 0x801545e8, reserved-voice mask 0x8012f9fc (read by
 *   allocator and SsUtAllKeyOff; setter not identified, so the bits
 *   are re-asserted every tick/flush),
 *   KON shadow 0x8014f500, KOF shadow 0x8015bc08,
 *   EON shadow 0x8014f54a, NON shadow 0x8014fe7c,
 *   card state 0x80147834 (1/3 = card access, from audio_clock.c).
 * SPU RAM ring is allocated once via native SpuMalloc (0x801069fc)
 * at first target Play and never freed; allocation failure falls
 * back to native Play for that cue.
 *
 * Source toggle (sections 9 and 32): route_a_ss_enabled mirrors
 * the global original/SS switch, which is the options-screen
 * "sound" item (formerly mono/stereo, relabelled SS/PS by the
 * boot patches).  The resident syncs it every tick and at Play
 * from the game config flags word 0x8019ba68 bit4 (0=SS,
 * 1=PS/original); the game initializes bit4=1, so boot is PS
 * until the user selects SS in the options.  It is consulted
 * only at Play: PS passes even matched target cues to native
 * Play.  There is no sound-test audition override: the
 * effective source is the global setting only.  Switching
 * sources is done manually in the options (a sound-select
 * SELECT toggle was tried in TRIAL38/39 and removed by user
 * decision).  SS streams originally had no fade-out (the
 * sweep fade was not audible as a fade in the user
 * environment, only as extended playback, and the stop
 * button did not stop).  TRIAL60 added an in-game fade;
 * TRIAL61/62 add a short sound-test-only fade-out (step
 * -3/tick, ~43 ticks) at cmd5, with no fade-in: the
 * native PS original has no start fade-in either
 * (section 49), so starts stay at immediate full volume.
 * Native (PS) fade is untouched.
 * RA_SS_DEFAULT is only the pre-sync initial value (default
 * PS); the config word wins from the first sync on.
 */
#include <stdint.h>
#include "srwf_route_a.h"
#include "route_a_spu.h"
#include "route_a_cue.h"
#include "route_a_cd.h"
#include "route_a_cd_hw.h"
#include "route_a_config.h"

#ifndef RA_SS_DEFAULT
#define RA_SS_DEFAULT 0
#endif

extern uint8_t __bss_start[], __bss_end[];
extern const uint8_t __ra_payload_start[], __ra_payload_end[];

/* Native calls with fixed GP, in route_a_entry.S. */
extern int ra_native_enter(void);
extern void ra_native_leave(void);
extern void ra_native_play(int, int, int);
extern void ra_native_stop(int);
extern void ra_native_close(int);
extern void ra_native_pause(int);
extern void ra_native_resume(int);
extern void ra_native_crescendo(int, int, int);
extern void ra_native_decrescendo(int, int, int);
extern void ra_native_volume(int, int, int);
extern void ra_native_all_key_off(int);
extern int ra_native_spu_malloc(int);
extern int ra_native_spu_free(int);
extern int ra_native_movie(int, int);
extern int ra_native_save(void);
extern int ra_native_sys_load(void);
extern int ra_native_sys_expand(void);
extern int ra_native_directory(int, int);
extern void ra_native_enqueue(int);
extern void ra_native_cd_driver_step(void);

/* Native addresses come from the generated route_a_config.h
 * (RA_ADDR_*, tools/route_a_targets.py): Final by default, F with
 * --target f.  SEQ buffer is 0x801a0000 in both games. */
#define SEQ_BASE 0x801a0000u
#define SEQ_CTX_TABLE RA_ADDR_SEQ_CTX_TABLE
#define CONTROL RA_ADDR_CONTROL
#define VOICE_RECORDS RA_ADDR_VOICE_RECORDS
#define VOICE_COUNT RA_ADDR_VOICE_COUNT
#define RESERVED_MASK RA_ADDR_RESERVED_MASK
#define KON_SHADOW RA_ADDR_KON_SHADOW
#define KOF_SHADOW RA_ADDR_KOF_SHADOW
#define EON_SHADOW RA_ADDR_EON_SHADOW
#define NON_SHADOW RA_ADDR_NON_SHADOW
#define CARD_STATE RA_ADDR_CARD_STATE

/* Diagnostics, readable in an emulator memory view. */
enum {
    D_INIT = 0, D_PLAYS, D_TARGET_PLAYS, D_NATIVE_PLAYS, D_STOPS,
    D_PAUSES, D_RESUMES, D_TICKS, D_REFILLS, D_UNDERRUNS,
    D_WRITE_DEFERS, D_LAPS, D_FAULTS, D_RING_ADDR, D_VOICES,
    D_ACTIVE_TRACK, D_ACTIVE_OWNER, D_IO_PAUSES, D_CARD_PAUSES,
    D_FLUSH_FIXES, D_MALLOC_FAILS, D_SEQ_SIZE, D_SEQ_HASH,
    D_MASTER_VOL, D_STAT_TIMEOUTS, D_DMA_TIMEOUTS, D_GENERATION,
    D_SS_ENABLED, D_TOGGLE_SWITCHES, D_TOGGLE_NATIVE_PLAYS,
    D_CONFIG_FLAGS, D_EFFECTIVE_SS,
    /* TRIAL04: tick-scheduler and LSAX observation.  LSAX is
     * recorded only; it no longer gates refill (writing it
     * latches it against loop-start updates until key-on). */
    D_SCHED_TICKS, D_SCHED_SLOTS, D_LSAX_RAW, D_LSAX_CHANGES,
    /* TRIAL06: SPU IRQ slot feedback. */
    D_IRQ_HITS, D_IRQ_FALLBACKS, D_IRQ_PENDING, D_IRQ_NEXT_SLOT,
    /* PoC-B: disc-stream loader and CD queue arbitration. */
    D_CD_STATE, D_CD_SLOTS_LOADED, D_CD_CHUNKS, D_CD_YIELDS,
    D_CD_ERRORS, D_CD_HEAD_TICKS, D_CD_PENDING_TRACK,
    D_CD_FALLBACKS, D_SYNC_WAITS, D_SYNC_TIMEOUTS, D_NAME_INJECT,
    D_CD_QUEUE,
    /* TRIAL03 stage discrimination for the ID-12 silence:
     * which file ID the loader began on, the first header word
     * actually read, start_cached failures, FNV-1a of the first
     * 256 cache bytes at head arrival (head content proof),
     * loader begins (low 16 bits: total count, high 16 bits:
     * last begun config index; the old 8-bits-per-track packing
     * was undefined for index >= 4 once the table grew past the
     * 2-track PoC), and the native CD mode word (header +0xc)
     * sampled each loader tick.  D_NAME_INJECT is 1 | file_id<<8
     * once the single container name has been injected (the old
     * per-track bitmask was undefined for index >= 32). */
    D_CD_FILE_ID, D_CD_HEADER0, D_CD_START_FAILS, D_CD_HEAD_FNV,
    D_CD_BEGINS, D_CD_MODE,
    /* TRIAL04: tick-side SEQ-change switch detection. */
    D_SEQ_SWITCHES, D_SEQ_TRACK,
    /* TRIAL05: switch-path discrimination.  Pause/resume hook
     * call counts, switches taken at resume, completed
     * incremental SEQ scans, last Play cue index. */
    D_PAUSE_CALLS, D_RESUME_CALLS, D_RESUME_SWITCHES,
    D_SEQ_SCANS, D_PLAY_IDX,
    /* TRIAL09: main-context loader drives at CD driver entry. */
    D_CD_DRIVES,
    /* TRIAL10 diagnosis: start_cached inputs and sra_start rc,
     * recorded on every attempt so a head-arrival failure shows
     * which validation/write stage rejected it. */
    D_START_RC, D_START_LOADED, D_START_TOTAL, D_START_INTRO,
    D_START_RING_SLOT, D_START_PLAYER_GEN, D_START_TRACK_LEFT,
    D_START_ATTEMPTS, D_START_INVALID_MASK, D_DRIVE_COOKIE,
    D_START_IO, D_START_LAYOUT_PITCH,
    /* Word at sra_start+12 sampled at init/play/head/after:
     * savestate showed it overwritten with 0x00000002, which
     * removes sra_start's frame allocation.  Stage samples
     * locate when the overwrite lands. */
    D_TEXT_WORD_INIT, D_TEXT_WORD_PLAY, D_TEXT_WORD_HEAD,
    D_TEXT_WORD_AFTER, D_TEXT_CHANGE_TICK, D_TEXT_CHANGE_PLAYS,
    D_TEXT_CHANGE_DRIVES, D_TEXT_CHANGE_WORD,
    D_TEXT_CHANGE_DRIVE_AT, D_TEXT_WORD_PLAY_LAST,
    /* TRIAL10 switch: unidentified-Play watch counters and the
     * last watch snapshot/follow identity. */
    D_WATCH_SETS, D_WATCH_FOLLOWS, D_WATCH_CLEARS,
    D_WATCH_TIMEOUTS, D_WATCH_SNAP_SIZE, D_WATCH_SNAP_HASH,
    D_WATCH_FOLLOW_IDX, D_WATCH_NATIVE_STOPS
};
volatile uint32_t route_a_diag[512]; /* [256..511] voice diag, section 43 */

/* TRIAL13 diagnosis: native manager transition trace.  Sampled
 * once per CD-driver-entry drive (main context, ~per frame);
 * an entry is appended only when the packed state changes.
 * diag[96] = entry count, diag[97] = last packed A,
 * diag[98] = last packed B, diag[99] = last SEQ word0.
 * Entries start at diag[100], 4 words each, ring of 22:
 *   tick, A, B, SEQ word0
 * A = bgm | load<<8 | play<<16 | (owner+1)<<24
 * B = cd_state | cd_pending<<8 | loader_state<<16 |
 *     (flags | plays<<4) << 24, where flags =
 *     watch_active | player.playing<<1 | (pending_track+1)<<2.
 * diag[94] counts ring releases (see free_ring). */
#define RA_TRACE_BASE 100u
#define RA_TRACE_MAX 22u
static void trace_sample(void);
static void service_refill(int from_tick);

/* Global original/SS toggle: 1 = SS stream for target cues,
 * 0 = everything native (PS).  Non-static so an emulator memory
 * view can read it by symbol; it is an output mirror of the
 * config sync below, not an input (pokes are overwritten). */
volatile uint32_t route_a_ss_enabled;
static struct ra_source_toggle source_toggle;

/* Game config flags word: *(0x801476d0)+0x14 with the struct at
 * fixed 0x8019ba54, so the word is 0x8019ba68; bit4 is the
 * options "sound" value.  The pointer is static EXE data, but
 * the flags word is BSS: it reads 0 (which would mean SS) from
 * resident init until the game writes the config defaults
 * (0x1d1, bit4=1).  Tick sync can observe that transient
 * (TRIAL21 switches counted it), so the word is not trusted
 * until a nonzero flags word -- or a cmd12 mono request in
 * the manager byte, which only a real SS/mono selection
 * issues -- has been seen; until then the PS default holds.
 * After that latch every value is trusted, including an
 * all-zero flags word from turning every config item off. */
#define CONFIG_FLAGS RA_ADDR_CONFIG_FLAGS
static int config_seen;
/* Set when the config flips SS->PS while a stream is playing
 * or loading (options exit reloads the config word, resetting
 * SS to PS); the CD drive (main context) stops the stream and
 * cancels the loader so neither competes with the following
 * native load / card save.  diag[232] counts these stops. */
static int flip_stop_pending;
/* Set on any user flip (SS->PS or PS->SS) once the config is
 * trusted: the CD drive re-requests the current BGM cue with
 * the native selection sequence so the selected source starts
 * at flip time instead of staying silent (SS->PS: the stream
 * is stopped and the native SEQ was muted) or staying on the
 * old source (PS->SS) until the next cue.  diag[209] counts
 * re-requests, [210] skips, [211] packs bgm | ss<<8. */
static int flip_rerequest_pending;
/* Loader issue arbitration against native screen generation
 * (TRIAL51 user report, reproduced locally TRIAL52): issuing a
 * chunk in a momentary queue-idle gap during generation lets
 * the chunk occupy the queue while the native code issues its
 * next load; synchronous reads then return -1 and callers that
 * ignore the result drop the load (options background garbage
 * / black screen, input dead in the user environment), and a
 * fast options exit froze on a black title with the queue in
 * state 3 / pending 0.  The loader therefore only issues after
 * the queue has been continuously idle for a gap of CD drives:
 * a short gap normally, and a long gap while a screen
 * transition may still be loading (set at options/sound-select
 * generation entry, at every stream Play registration, and at
 * every cmd5 immediate stop).  diag[238] counts transition
 * holds released, [239] the idle-drive count at the last
 * chunk issue gate sample. */
static int cd_idle_drives;
static int cd_transition_hold;
/* Manager mono byte (cmd12 state, display index in the in-game
 * config) and the SEQ driver mono flag it drives through the
 * setters at 0x8010650c/0x8010651c.  The boot patch makes the
 * mono setter write 0, so the driver flag must stay 0 (stereo)
 * in both SS and PS selections; diag[217] packs the current
 * pair and diag[218] latches any tick/play sample with the
 * driver flag set after the config struct exists. */
#define MANAGER_MONO_BYTE RA_ADDR_MANAGER_MONO_BYTE
#define DRIVER_MONO_FLAG RA_ADDR_DRIVER_MONO_FLAG

static uint32_t rd32(uint32_t addr) { return *(volatile uint32_t *)addr; }
static uint16_t rd16(uint32_t addr) { return *(volatile uint16_t *)addr; }
static uint8_t rd8(uint32_t addr) { return *(volatile uint8_t *)addr; }

static void sync_toggle_diag(void)
{
    route_a_diag[D_SS_ENABLED] = route_a_ss_enabled ? 1u : 0u;
    route_a_diag[D_TOGGLE_SWITCHES] = source_toggle.switches;
    route_a_diag[D_EFFECTIVE_SS] =
        (uint32_t)ra_toggle_route_ss(&source_toggle, 1);
}

/* Sync the global toggle from the options "sound" config bit.
 * Called every audio tick and at Play, so a flip in the options
 * (or the in-game config, same bit) applies from the next Play;
 * a playing stream is never stopped or restarted by a flip. */
static void sync_source_toggle(void)
{
    uint32_t flags = rd32(CONFIG_FLAGS);
    route_a_diag[D_CONFIG_FLAGS] = flags;
    route_a_diag[217] = rd8(MANAGER_MONO_BYTE) |
                        ((uint32_t)rd8(DRIVER_MONO_FLAG) << 8);
    if (rd8(DRIVER_MONO_FLAG)) route_a_diag[218] = 1;
    if (!config_seen && !flags && !rd8(MANAGER_MONO_BYTE)) {
        sync_toggle_diag();
        return;
    }
    config_seen = 1;
    {
        /* The manager mono byte is the authoritative toggle
         * state: cmd12 sets it on every user flip (options
         * and in-game config) and on config-load sync, while
         * the config flags word alone is not.  Leaving the
         * options reloads the flags word from the card (or
         * defaults when no SYS save exists), resetting bit4
         * to PS even though the user just selected SS and
         * the manager byte still holds SS (measured
         * TRIAL47: flags 0x1d1, manager byte 1, title back
         * to PS and the option showing PS on re-entry).
         * Follow the manager byte and write bit4 back to
         * match, so the selection survives the reload and
         * applies everywhere from then on (stereo/mono
         * scope).  Card persistence itself still rides the
         * existing SYS/DAT save path for bit4. */
        int was_ss = source_toggle.ss_enabled;
        int ss = rd8(MANAGER_MONO_BYTE) != 0;
        uint32_t want = ss ? (flags & ~0x10u) : (flags | 0x10u);
        if (want != flags) {
            *(volatile uint32_t *)CONFIG_FLAGS = want;
            route_a_diag[D_CONFIG_FLAGS] = want;
            route_a_diag[234]++;
        }
        ra_toggle_set(&source_toggle, ss);
        if (was_ss && !source_toggle.ss_enabled)
            flip_stop_pending = 1;
        if (was_ss != source_toggle.ss_enabled)
            flip_rerequest_pending = 1;
    }
    route_a_ss_enabled = source_toggle.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
}

/* Screen generation-entry hooks.  They only count entries in
 * diag[219] now: the sound-select SELECT toggle that used
 * the screen state was removed (user decision, TRIAL39
 * follow-up), and the hooks are kept so the boot patch set
 * is unchanged.  diag[219] = sound-select entries<<8 |
 * options entries<<16. */
static int st_active;
/* Sound-select track index byte (0-based, savestate diff
 * No.1=0 / No.32=31).  Generation resets it on every entry;
 * keep the last selection while moving sound-select ->
 * options -> sound-select, and drop it when the options
 * are entered from anywhere else (title included, where
 * resetting is acceptable per user decision).
 * diag[236] = saved index+1, [237] = restore writes. */
#define ST_SELECTION RA_ADDR_SOUNDTEST_SELECTION
static int st_saved_selection = -1;
static int st_restore_frames;
static int st_inject_step;
static int st_inject_wait;
void ra_sound_select_enter_impl(void)
{
    st_active = 1;
    cd_transition_hold = 1;
    cd_idle_drives = 0;
    if (st_saved_selection > 0) {
        /* Writing the index byte alone does not redraw the
         * static track title (TRIAL50: byte=1, display
         * NO.1), so replay the selection with pad injection:
         * right,right to the next button, circle once per
         * saved index, left,left back to play. */
        st_restore_frames = 1;
        st_inject_step = 0;
        st_inject_wait = 120;
    }
    route_a_diag[219] =
        (((route_a_diag[219] >> 8) + 1u & 0xffu) << 8) |
        (route_a_diag[219] & 0xff0000u);
}

void ra_options_enter_impl(void)
{
    cd_transition_hold = 1;
    cd_idle_drives = 0;
    if (!st_active) {
        st_saved_selection = -1;
        route_a_diag[236] = 0;
    }
    st_active = 0;
    route_a_diag[219] = (route_a_diag[219] & 0xff00u) |
        (((route_a_diag[219] >> 16) + 1u & 0xffu) << 16);
}

/* Pad input update wrapper target: selection-restore
 * injection (see ra_sound_select_enter_impl).  Pad words at
 * 0x80153b58: pressed +2, held +4, repeat +6, mirrored
 * second pad +18/+20/+22.  Bits: circle 0x0020, right
 * 0x2000, left 0x8000. */
void ra_input_inject_impl(void)
{
    volatile uint16_t *pad;
    uint16_t bit;
    int total;
    if (!st_restore_frames || !st_active) return;
    if (st_inject_wait > 0) {
        st_inject_wait--;
        return;
    }
    total = 2 + st_saved_selection + 2;
    if (st_inject_step >= total) {
        st_restore_frames = 0;
        return;
    }
    if (st_inject_step < 2)
        bit = 0x2000u;
    else if (st_inject_step < 2 + st_saved_selection)
        bit = 0x0020u;
    else
        bit = 0x8000u;
    pad = (volatile uint16_t *)RA_ADDR_PAD_BASE;
    pad[1] |= bit; pad[2] |= bit; pad[3] |= bit;
    pad[9] |= bit; pad[10] |= bit; pad[11] |= bit;
    route_a_diag[237]++;
    st_inject_step++;
    st_inject_wait = 12;
}

static struct sra_player player;
static struct ra_spu spu;
static uint32_t generation;
static int initialized;
static int active_owner;
static int active_track;
static int user_paused;
static int io_depth;
static int movie_depth;
static int card_held;
static unsigned voices[2];
static int voices_latched;
static uint32_t ring_addr; /* 0 = not allocated */
static uint16_t master_l, master_r; /* 0..127 */
static uint16_t player_vol;         /* 0..0x3fff from the model */
static int prefill_wait;
static struct ra_tick_sched tick_sched;
static uint32_t last_lsax;
/* SPU IRQ slot feedback state (TRIAL06).  irq_next_slot is the
 * ring slot whose start address is armed in IRQA; when the
 * playhead enters it the STATX IRQ9 flag sets, the previous
 * slot is complete and gets refilled.  pending_refills counts
 * completed slots not yet written back (write deferral retries
 * on later ticks; the source position does not advance until
 * the write succeeds).  refilled_slots is the total written
 * back since key-on, compared against the tick estimate only
 * as a watchdog: if the estimate runs more than two slots
 * ahead of IRQ-driven refills, the IRQ path is presumed dead
 * and refill falls back to tick counting (TRIAL04 behaviour)
 * for the rest of the track. */
static unsigned irq_next_slot;
static unsigned pending_refills;
static uint32_t refilled_slots;
static int irq_armed;
static int irq_dead;
static uint32_t irq_hits_track;
/* Desync recovery state.  TRIAL67 fired on a fixed 56-tick
 * hit gap and TRIAL68 advanced the resume position by the
 * gap; that recovered the boot-options No.3 / intermission
 * entrance (true lost boundaries) but false-fired wherever
 * the tick runs fast against audio time, turning each fire
 * into a skip -- instability that moved scene to scene
 * (dialogue idle, battle, map title).  TRIAL69 replaces the
 * fixed threshold with the rate-invariant evidence machine
 * in route_a_cue (ra_desync_*): a long interval only
 * suspects, the next interval distinguishes a tick-rate
 * change from collapsed boundaries, and thresholds scale
 * with the measured cadence.  diag[493]=re-syncs,
 * diag[496]=tick gap at last re-sync, diag[497]=advance
 * slots, diag[498]=interval estimate ticks at re-sync,
 * diag[499]=hits at re-sync, diag[500]=suspect entries,
 * diag[501]=rate-change cancels, diag[502]=last suspect
 * interval, diag[503]=current interval estimate ticks. */
static uint32_t last_irq_tick;
static struct ra_desync desync;
static int resync_pending;
/* Set when the IRQ flag fires after the watchdog had already
 * declared it dead and tick-driven refill took over: the refill
 * position may have raced ahead of the playhead (fast-forward
 * loading runs guest ticks far faster than audio time, so the
 * tick estimate can lap the ring before the first flag), and
 * the stream re-syncs on that late hit instead of staying in
 * fallback for the rest of the track. */
static int irq_late;
/* Sensor voice (see ra_sensor_slot_index): a third reserved
 * voice plays a silent 64-slot sample (8 blocks/slot at
 * pitch/64) keyed on with the pair; its LSAX readback is
 * the completed-slot bound refill must not pass, replacing
 * the tick guard whenever the sensor is alive.  The tick
 * guard stays as fallback for allocation failure, a pitch
 * not divisible by 64, or LSAX never advancing (watchdog).
 * diag[507]=sensor completed slots this key-on,
 * [508]=sensor deferrals, [509]=re-keys | dead<<16,
 * [510]=sensor SPU address, [511]=index | voice<<8 |
 * active<<16 | dead<<17. */
#define RA_SENSOR_SLOTS 64u
#define RA_SENSOR_BLOCKS_PER_SLOT 8u
#define RA_SENSOR_BYTES \
    (RA_SENSOR_SLOTS * RA_SENSOR_BLOCKS_PER_SLOT * 16u)
#define RA_SENSOR_SLOT_BYTES (RA_SENSOR_BLOCKS_PER_SLOT * 16u)
#define RA_SENSOR_REKEY_AT 60u
static unsigned sensor_voice = 0xffu; /* until latched */
static uint32_t sensor_addr; /* 0 = not allocated */
static uint32_t sensor_base;
static unsigned sensor_index;
static uint32_t sensor_completed;
static uint16_t sensor_pitch;
static int sensor_active;
static int sensor_dead;
static uint32_t sensor_last_change_hits;
static uint32_t saved_irqa;
static int irqa_saved;
static volatile int busy;
/* PoC-B pending stream start: Play registers the request, the
 * tick drives the CD loader, playback keys on at head arrival.
 * pending_track -1 = none; started tracks keep pending fields
 * for error fallback until stopped. */
static struct ra_cd_loader cd_loader;
static int pending_track = -1;
static int pending_owner = -1;
static int pending_mode, pending_loops;
static int pending_started;
static uint32_t pending_tick;
static int loader_wanted; /* begin once loader settles to idle */
/* TRIAL58 head-start shortening.  prefetch_active: the loader
 * was started from the manager BGM byte change (cmd0 time,
 * before Play identifies the cue by SEQ hash) and pending_owner
 * is still -1; Play adopts it if the SEQ identity matches.
 * cache_track: which track's slot pairs the cache currently
 * holds (cd_loader.slots_loaded of them), for same-track reuse
 * after a stop.  resume_slots: frontier a loader begin should
 * resume from instead of reloading the head.
 * diag[220]=prefetch starts, [221]=adoptions,
 * [222]=prefetch head-ready before Play, [223]=prefetch
 * cancels, [224]=last adoption tick, [225]=slots resident at
 * adoption, [226]=last prefetch start tick, [227]=last stream
 * start tick, [228]=same-track cache reuses,
 * [233]=slots refilled from the CD-drive context. */
static int prefetch_active;
static int cache_track[2] = {-1, -1};
static uint32_t cache_slots[2];
static int cache_cur;
static int pending_slot;
static int active_slot;
static uint32_t resume_slots;
/* TRIAL60: two whole-song cache slots in 16MB RAM (map song
 * retained across a battle), plus in-game fade gain. */
static int fade_gain = 127;
static int fade_step;
static int fade_out_pending;
/* TRIAL62: while a sound-test fade-out runs, freeze the
 * master volume copied from the manager.  The native cmd5
 * fade also decays the manager volume (88 -> 0 over 88
 * ticks); multiplying both decays made the TRIAL61
 * 22-tick fade effectively inaudible (double attenuation,
 * -20dB in ~0.25s).  With the master frozen, fade_gain is
 * the only attenuation. */
static int fade_freeze_master;
static uint32_t cache_base_for(int slot)
{
    return RA_CACHE_BASE + (uint32_t)slot * 0x600000u;
}
static int choose_cache_slot(int idx)
{
    if (cache_track[0] == idx) return 0;
    if (cache_track[1] == idx) return 1;
    return player.playing ? (active_slot ^ 1) : cache_cur ^ 1;
}
static uint8_t last_bgm;
static int last_bgm_valid;
/* Incremental SEQ scan state for tick-side switch detection.
 * Budget per tick bounds the hash cost inside the audio tick;
 * see ra_seq_scan in route_a_cue.h for why a whole-SEQ hash
 * per tick (TRIAL04) starved pad input. */
static struct ra_seq_scan seq_scan;
#define RA_SEQ_SCAN_BUDGET 1024u
/* Unidentified-Play watch state (see ra_watch_decide).  Armed
 * only when a Play that supersedes a playing/pending stream
 * cannot identify its cue from the SEQ buffer yet; the tick
 * then waits for the new SEQ to land and follows it if it is a
 * target cue.  Window is generous against archive load + fade
 * (~5s measured) and bounded so a genuine native cue whose SEQ
 * never changes the buffer cannot hijack a later track. */
static int watch_active;
static int watch_owner, watch_mode, watch_loops;
static uint32_t watch_snap_size, watch_snap_hash;
static uint32_t watch_deadline_tick;
#define RA_WATCH_WINDOW_TICKS 900u

static void sample_text_word(unsigned diag_index)
{
    route_a_diag[diag_index] = rd32((uint32_t)sra_start + 12u);
}

static void trace_sample(void)
{
    uint32_t a = (uint32_t)rd8(CONTROL + 0x148u) |
                 ((uint32_t)rd8(CONTROL + 0x14au) << 8) |
                 ((uint32_t)rd8(CONTROL + 0x14bu) << 16) |
                 (((uint32_t)(rd32(CONTROL + 0x14cu) + 1u) & 0xffu) << 24);
    uint32_t flags = (watch_active ? 1u : 0u) |
                     (player.playing ? 2u : 0u) |
                     ((uint32_t)(pending_track + 1) << 2);
    uint32_t b = (rd32(RA_ADDR_CD_HEADER) & 0xffu) |
                 ((rd32(RA_ADDR_CD_HEADER + 4u) & 0xffu) << 8) |
                 (((uint32_t)cd_loader.state & 0xffu) << 16) |
                 (((flags | (route_a_diag[D_PLAYS] << 4)) & 0xffu) << 24);
    uint32_t seq0 = rd32(SEQ_BASE);
    uint32_t n;
    /* CD/loader bytes toggle every chunk and would fill the
     * trace before the switch; only manager/identity changes
     * are recorded (b's low 24 bits are still stored). */
    if (a == route_a_diag[97] &&
        (b & 0xff000000u) == (route_a_diag[98] & 0xff000000u) &&
        seq0 == route_a_diag[99])
        return;
    route_a_diag[97] = a;
    route_a_diag[98] = b;
    route_a_diag[99] = seq0;
    n = route_a_diag[96];
    route_a_diag[RA_TRACE_BASE + (n % RA_TRACE_MAX) * 4u] =
        route_a_diag[D_TICKS];
    route_a_diag[RA_TRACE_BASE + (n % RA_TRACE_MAX) * 4u + 1u] = a;
    route_a_diag[RA_TRACE_BASE + (n % RA_TRACE_MAX) * 4u + 2u] = b;
    route_a_diag[RA_TRACE_BASE + (n % RA_TRACE_MAX) * 4u + 3u] = seq0;
    route_a_diag[96] = n + 1u;
}
static void wr16(uint32_t addr, uint16_t v)
{
    *(volatile uint16_t *)addr = v;
}
static uint32_t voice_mask(void)
{
    return (1u << voices[0]) | (1u << voices[1]);
}

/* Pair plus sensor: the set native code must not allocate,
 * steal, key off or pitch-modulate. */
static uint32_t reserved_mask(void)
{
    return voice_mask() |
           (sensor_voice < 24u ? (1u << sensor_voice) : 0u);
}

static int valid_owner(int owner)
{
    return owner >= 0 && owner < 5 &&
           rd32(SEQ_CTX_TABLE + (uint32_t)owner * 4u) != 0;
}

/* Latch the reserved pair once the native voice count is known, then
 * keep the allocator/AllKeyOff exclusion and the voice records in a
 * state native code will not allocate, steal or auto-key-off. */
static void assert_reservation(void)
{
    uint32_t count = *(volatile uint8_t *)VOICE_COUNT;
    unsigned i;
    if (count < 2u || count > 24u) return;
    if (!voices_latched) {
        voices[0] = RA_VOICE_L;
        voices[1] = RA_VOICE_R;
        if (voices[0] >= count || voices[1] >= count ||
            voices[0] == voices[1]) {
            voices[0] = count - 2u;
            voices[1] = count - 1u;
        }
        /* Sensor takes the next voice below the pair (21 for
         * the usual 22/23), the one native allocation reaches
         * last. */
        sensor_voice = voices[0] > 0u ? voices[0] - 1u
                                      : voices[1] + 1u;
        if (sensor_voice >= count ||
            sensor_voice == voices[0] ||
            sensor_voice == voices[1])
            sensor_voice = count >= 3u ? count - 3u : 0xffu;
        voices_latched = 1;
        route_a_diag[D_VOICES] = voices[0] | (voices[1] << 8);
    }
    *(volatile uint32_t *)RESERVED_MASK |= reserved_mask();
    for (i = 0; i < 3; i++) {
        unsigned v = i < 2u ? voices[i] : sensor_voice;
        if (v >= 24u) continue;
        uint8_t *rec = (uint8_t *)(VOICE_RECORDS + v * 54u);
        rec[29] = 1;                    /* state: in use, not noise */
        wr16((uint32_t)rec + 6u, 0x7fffu); /* envelope field nonzero */
        wr16((uint32_t)rec + 16u, 0xffffu); /* owner/vab/program/key */
        wr16((uint32_t)rec + 18u, 0xffffu);
        wr16((uint32_t)rec + 20u, 0xffffu);
        wr16((uint32_t)rec + 22u, 0xffffu);
        wr16((uint32_t)rec + 26u, 0x7fffu); /* priority: steal last */
        wr16((uint32_t)rec + 30u, 0);       /* auto-update callbacks */
        wr16((uint32_t)rec + 42u, 0);
    }
}

static void clear_shadow_bits(void)
{
    static const uint32_t shadows[4] = {KON_SHADOW, KOF_SHADOW,
                                        EON_SHADOW, NON_SHADOW};
    unsigned i;
    if (!voices_latched) return;
    for (i = 0; i < 4; i++) {
        wr16(shadows[i],
             (uint16_t)(rd16(shadows[i]) & ~(uint16_t)reserved_mask()));
        *(volatile uint8_t *)(shadows[i] + 2u) &=
            (uint8_t)~(reserved_mask() >> 16);
    }
}

/* Called after every native Flush (hook wrapper): Flush rewrites
 * EON/NON from shadow, so clear both shadow (next Flush) and the
 * hardware registers (this Flush), and re-assert the reservation. */
void ra_flush_fix_impl(void)
{
    if (!initialized) return;
    assert_reservation();
    clear_shadow_bits();
    if (voices_latched) ra_spu_clear_masks(&spu, reserved_mask());
    route_a_diag[D_FLUSH_FIXES]++;
}

static uint16_t scaled(uint16_t vol, uint16_t master)
{
    return (uint16_t)(((uint32_t)vol * master) / 127u);
}


static void apply_volume(void)
{
    /* diag[212..215]: last written left volume, master/gain
     * packed, latched/playing, apply count. */
    route_a_diag[212] = scaled(player_vol, master_l);
    route_a_diag[213] = master_l | (master_r << 8);
    route_a_diag[214] = (voices_latched ? 1u : 0u) |
                        (player.playing ? 2u : 0u) |
                        ((uint32_t)voices[0] << 8) |
                        ((uint32_t)voices[1] << 16);
    route_a_diag[215]++;
    if (!voices_latched) return;
    if (!player.playing || player.paused) {
        /* Volume commands for a pending cue must not resurrect
         * the stopped stream voices (see ADSR2 note in
         * route_a_spu.c); master is already recorded above and
         * applies at key-on. */
        ra_spu_voice_volume(&spu, voices[0], 0, 0);
        ra_spu_voice_volume(&spu, voices[1], 0, 0);
        return;
    }
    ra_spu_voice_volume(&spu, voices[0],
        scaled(scaled(player_vol, master_l), (uint16_t)fade_gain), 0);
    ra_spu_voice_volume(&spu, voices[1], 0,
        scaled(scaled(player_vol, master_r), (uint16_t)fade_gain));
}

/* --- sra_io callbacks --- */
static int io_spu_write(void *ctx, unsigned channel, uint32_t offset,
                        const uint8_t *data, uint32_t bytes)
{
    int rc;
    (void)ctx;
    rc = ra_spu_write(&spu, ring_addr + channel * (RA_RING_BLOCKS * 16u) +
                                offset,
                      data, bytes, prefill_wait);
    if (rc != 0)
        route_a_diag[D_WRITE_DEFERS]++;
    else
        route_a_diag[D_REFILLS]++;
    route_a_diag[D_STAT_TIMEOUTS] = spu.stat_timeouts;
    route_a_diag[D_DMA_TIMEOUTS] = spu.dma_timeouts;
    return rc;
}

static uint32_t slot_irq_addr(unsigned slot)
{
    return ring_addr + slot * RA_SLOT_BLOCKS * 16u;
}

static void irq_arm_next(void)
{
    ra_spu_irq_arm(&spu, slot_irq_addr(irq_next_slot));
    irq_armed = 1;
    route_a_diag[D_IRQ_NEXT_SLOT] = irq_next_slot;
}

static void irq_disarm(void)
{
    if (!irq_armed) return;
    ra_spu_irq_ack(&spu);
    if (irqa_saved) {
        /* Restore the native IRQ address; enable stays cleared
         * (native state was disabled in every observed build;
         * if it was enabled, the flag poll below would have
         * consumed native IRQs, which the diag counters show). */
        ra_spu_irq_arm(&spu, saved_irqa);
        ra_spu_irq_ack(&spu);
    }
    irq_armed = 0;
}

static void io_key_on(void *ctx, uint16_t pitch)
{
    (void)ctx;
    assert_reservation();
    clear_shadow_bits();
    ra_spu_clear_masks(&spu, reserved_mask());
    ra_spu_voice_setup(&spu, voices[0], ring_addr, pitch,
                       scaled(player_vol, master_l), 0);
    ra_spu_voice_setup(&spu, voices[1],
                       ring_addr + RA_RING_BLOCKS * 16u, pitch, 0,
                       scaled(player_vol, master_r));
    /* Refill timing is counted from this key-on; LSAX was set
     * to the ring start by voice_setup above and is never
     * written again while playing.  Slot completion feedback
     * comes from the SPU IRQ flag armed at the slot-1 boundary;
     * the tick scheduler runs only as a watchdog/fallback. */
    ra_tick_sched_init(&tick_sched, RA_SLOT_BLOCKS, pitch);
    last_lsax = ring_addr;
    route_a_diag[D_SCHED_TICKS] = 0;
    route_a_diag[D_SCHED_SLOTS] = 0;
    route_a_diag[D_LSAX_RAW] = ring_addr;
    if (!irqa_saved) {
        saved_irqa = ra_spu_irq_addr(&spu);
        irqa_saved = 1;
    }
    irq_next_slot = 1u % (RA_RING_BLOCKS / RA_SLOT_BLOCKS);
    pending_refills = 0;
    refilled_slots = 0;
    irq_dead = 0;
    irq_hits_track = 0;
    irq_late = 0;
    last_irq_tick = route_a_diag[D_TICKS];
    /* Nominal ticks/slot x16: slot samples (512*28) at pitch,
     * 60 ticks/s.  19.5 ticks at pitch 0x1000. */
    /* 312 = 19.5 ticks x16 at pitch 0x1000, RA_SLOT_BLOCKS
     * 512; scaled by pitch.  32-bit only: no __udivdi3 in the
     * freestanding resident. */
    ra_desync_init(&desync,
                   pitch ? (312u * 4096u) / (uint32_t)pitch
                         : 19u * 16u);
    route_a_diag[503] = desync.interval_x16 >> 4;
    route_a_diag[D_IRQ_PENDING] = 0;
    /* Sensor voice: same key-on instant as the pair, pitch
     * scaled so one sensor slot (8 blocks) lasts exactly one
     * ring slot (512 blocks at track pitch).  Requires the
     * pitch to divide by 64 (every catalog track is 0x1000,
     * sensor pitch 0x40); otherwise the tick guard remains
     * in charge.  Volume zero; LSAX is set by voice_setup
     * and then only read back. */
    sensor_active = 0;
    sensor_dead = 0;
    sensor_base = 0;
    sensor_index = 0;
    sensor_completed = 0;
    sensor_last_change_hits = 0;
    if (sensor_addr && sensor_voice < 24u && pitch &&
        (pitch % 64u) == 0u) {
        sensor_pitch = (uint16_t)(pitch / 64u);
        ra_spu_voice_setup(&spu, sensor_voice, sensor_addr,
                           sensor_pitch, 0, 0);
        sensor_active = 1;
    }
    route_a_diag[507] = 0;
    route_a_diag[510] = sensor_addr;
    route_a_diag[511] = (sensor_voice << 8) |
                        (sensor_active ? (1u << 16) : 0u);
    irq_arm_next();
    ra_spu_key_on(&spu, sensor_active ? reserved_mask()
                                      : voice_mask());
}

static void io_key_off(void *ctx)
{
    (void)ctx;
    irq_disarm();
    pending_refills = 0;
    if (!voices_latched) return;
    /* Zero volume first: release-rate tail must not leak into
     * pause/stop regardless of ADSR2. */
    ra_spu_voice_volume(&spu, voices[0], 0, 0);
    ra_spu_voice_volume(&spu, voices[1], 0, 0);
    if (sensor_voice < 24u)
        ra_spu_voice_volume(&spu, sensor_voice, 0, 0);
    sensor_active = 0;
    ra_spu_key_off(&spu, reserved_mask());
}

static void io_set_volume(void *ctx, uint16_t left, uint16_t right)
{
    (void)ctx;
    (void)right;
    player_vol = left;
    apply_volume();
}

static struct sra_io make_io(void)
{
    struct sra_io io;
    io.context = 0;
    io.spu_write = io_spu_write;
    io.key_on = io_key_on;
    io.key_off = io_key_off;
    io.set_volume = io_set_volume;
    return io;
}

/* --- .ras payload --- */
struct ras_header {
    uint32_t magic, rate, pitch, intro_blocks, loop_blocks, total_blocks;
    uint32_t intro_end, loop_end, channel_bytes;
};

static int parse_ras(const struct ra_track_cfg *cfg, struct sra_track *track)
{
    const uint8_t *base = __ra_payload_start + cfg->payload_offset;
    const struct ras_header *h = (const struct ras_header *)base;
    if (cfg->payload_offset + cfg->payload_bytes >
        (uint32_t)(__ra_payload_end - __ra_payload_start))
        return -1;
    if (cfg->payload_bytes < 64u || h->magic != 0x31534152u /* RAS1 */)
        return -1;
    if (!h->pitch || h->pitch > 0x3fffu || h->total_blocks <= h->intro_blocks)
        return -1;
    if (h->channel_bytes != h->total_blocks * 16u ||
        cfg->payload_bytes != 64u + 2u * h->channel_bytes)
        return -1;
    track->layout = 0;
    track->left = base + 64u;
    track->right = base + 64u + h->channel_bytes;
    track->intro_blocks = h->intro_blocks;
    track->total_blocks = h->total_blocks;
    track->pitch = (uint16_t)h->pitch;
    return 0;
}

static void stop_stream(void)
{
    /* diag[208]: last stop tick.  diag[229] counts immediate
     * stops at cmd5 (see ra_fade_out_impl). */
    route_a_diag[208] = route_a_diag[D_TICKS];
    if (player.playing) {
        sra_stop(&player, generation);
        route_a_diag[D_STOPS]++;
    }
    active_owner = -1;
    active_track = -1;
    resync_pending = 0;
    route_a_diag[D_ACTIVE_TRACK] = 0xffffffffu;
    route_a_diag[D_ACTIVE_OWNER] = 0xffffffffu;
}

/* TRIAL13: the 64KiB ring, allocated once and never freed,
 * fragments the SPU RAM heap; the native manager's VAB
 * allocation (cmd1 stage1) then fails for large VABs
 * (bgm=5 NO.10) and the selection sequence ends without
 * Play.  Release the ring when the manager stops/closes the
 * old cue -- that is before the VAB allocation in stage1 --
 * and let ensure_ring() reallocate at the next stream start.
 * diag[94] counts releases. */
static void free_ring(void)
{
    if (sensor_addr) {
        ra_native_spu_free((int)sensor_addr);
        sensor_addr = 0;
        sensor_active = 0;
        route_a_diag[510] = 0;
    }
    if (!ring_addr) return;
    ra_native_spu_free((int)ring_addr);
    ring_addr = 0;
    route_a_diag[D_RING_ADDR] = 0;
    route_a_diag[94]++;
}

static void apply_pause(void)
{
    /* TRIAL60: card/directory access no longer pauses the
     * stream (PS does not stop; CD/card speedup premise).
     * Movie playback still pauses. */
    int desired = user_paused || movie_depth > 0;
    if (!player.playing || desired == player.paused) return;
    if (desired) {
        /* No playhead register exists (voice +12 is ENVX), so
         * pause/resume granularity stays one slot. */
        if (sra_pause(&player, generation) == SRA_OK)
            route_a_diag[D_PAUSES]++;
    } else {
        prefill_wait = 1;
        if (sra_resume(&player, generation) == SRA_OK)
            route_a_diag[D_RESUMES]++;
        prefill_wait = 0;
    }
}


/* --- PoC-B disc stream --- */
static int ensure_ring(void)
{
    int addr;
    if (ring_addr) return 0;
    addr = ra_native_spu_malloc((int)(RA_RING_BLOCKS * 32u));
    if (addr < 0x1010 || (addr & 15) ||
        (uint32_t)addr + RA_RING_BLOCKS * 32u > 512u * 1024u) {
        route_a_diag[D_MALLOC_FAILS]++;
        return -1;
    }
    ring_addr = (uint32_t)addr;
    route_a_diag[D_RING_ADDR] = ring_addr;
    return 0;
}

/* Allocate and write the silent sensor sample.  Failure is
 * not fatal: the tick guard remains as fallback.  Freed
 * together with the ring (free_ring) so the native VAB
 * heap sees the same lifetime as the ring. */
static int ensure_sensor(void)
{
    static uint8_t buf[1024];
    int addr;
    uint32_t block;
    if (sensor_addr) return 0;
    addr = ra_native_spu_malloc((int)RA_SENSOR_BYTES);
    if (addr < 0x1010 || (addr & 15) ||
        (uint32_t)addr + RA_SENSOR_BYTES > 512u * 1024u)
        return -1;
    for (block = 0;
         block < RA_SENSOR_SLOTS * RA_SENSOR_BLOCKS_PER_SLOT;
         block += sizeof buf / 16u) {
        uint32_t i;
        for (i = 0; i < sizeof buf; i++) buf[i] = 0;
        for (i = 0; i < sizeof buf / 16u; i++) {
            uint32_t b = block + i;
            /* Loop-start at each slot boundary so LSAX
             * tracks the entered slot; end+repeat on the
             * last block as a safety net (the caller
             * re-keys at slot 60, before the end). */
            buf[i * 16u + 1u] =
                (uint8_t)(((b % RA_SENSOR_BLOCKS_PER_SLOT) == 0
                               ? 4u
                               : 0u) |
                          (b == RA_SENSOR_SLOTS *
                                        RA_SENSOR_BLOCKS_PER_SLOT -
                                    1u
                               ? 3u
                               : 0u));
        }
        if (ra_spu_write(&spu, (uint32_t)addr + block * 16u,
                         buf, sizeof buf, 1) != 0) {
            ra_native_spu_free(addr);
            return -1;
        }
    }
    sensor_addr = (uint32_t)addr;
    route_a_diag[510] = sensor_addr;
    return 0;
}

static void read_master_volume(void)
{
    uint16_t vol_l = rd16(CONTROL + 0x144u);
    uint16_t vol_r = rd16(CONTROL + 0x146u);
    if (vol_l <= 127u) master_l = vol_l;
    if (vol_r <= 127u) master_r = vol_r;
    route_a_diag[D_MASTER_VOL] = master_l | (master_r << 8);
}

/* Key on a stream track whose cache holds loaded_blocks. */
static int start_cached(int idx, int owner, uint32_t loaded_blocks)
{
    const struct ra_track_cfg *cfg = &ra_tracks[idx];
    struct sra_track track;
    track.layout = 1;
    track.left = (const uint8_t *)cache_base_for(pending_slot);
    track.right = 0;
    track.intro_blocks = cfg->intro_blocks;
    track.total_blocks = cfg->total_blocks;
    track.pitch = cfg->pitch;
    assert_reservation();
    if (!voices_latched || ensure_ring() != 0) return -1;
    (void)ensure_sensor(); /* fallback: tick guard */
    read_master_volume();
    if (player.playing) stop_stream();
    prefill_wait = 1;
    route_a_diag[D_START_ATTEMPTS]++;
    route_a_diag[D_START_LOADED] = loaded_blocks;
    route_a_diag[D_START_TOTAL] = track.total_blocks;
    route_a_diag[D_START_INTRO] = track.intro_blocks;
    route_a_diag[D_START_RING_SLOT] =
        player.ring_blocks | (player.slot_blocks << 16);
    route_a_diag[D_START_PLAYER_GEN] = player.generation;
    route_a_diag[D_START_TRACK_LEFT] = (uint32_t)track.left;
    {
        struct sra_io io = make_io();
        uint32_t mask = 0;
        if (!player.ring_blocks || !player.slot_blocks ||
            player.ring_blocks % player.slot_blocks ||
            player.ring_blocks / player.slot_blocks < 2 ||
            player.slot_blocks > 1024u)
            mask |= 1u;
        if (!track.left) mask |= 2u;
        if (track.layout == 0 && !track.right) mask |= 4u;
        if (track.layout > 1) mask |= 8u;
        if (!io.spu_write || !io.key_on || !io.key_off ||
            !io.set_volume)
            mask |= 16u;
        if (track.total_blocks <= track.intro_blocks) mask |= 32u;
        if (loaded_blocks > track.total_blocks) mask |= 64u;
        if (player.generation == 0xffffffffu) mask |= 128u;
        route_a_diag[D_START_INVALID_MASK] = mask;
        route_a_diag[D_START_IO] =
            (uint32_t)io.spu_write ^ (uint32_t)io.key_on ^
            (uint32_t)io.key_off ^ (uint32_t)io.set_volume;
        route_a_diag[D_START_LAYOUT_PITCH] =
            track.layout | ((uint32_t)track.pitch << 8);
        sample_text_word(D_TEXT_WORD_HEAD);
        int rc = sra_start(&player, &track, loaded_blocks, io,
                           &generation);
        route_a_diag[D_START_RC] = (uint32_t)rc;
        sample_text_word(D_TEXT_WORD_AFTER);
        if (rc != SRA_OK) {
            prefill_wait = 0;
            route_a_diag[D_FAULTS]++;
            return -1;
        }
    }
    prefill_wait = 0;
    active_owner = owner;
    active_track = idx;
    active_slot = pending_slot;
    fade_out_pending = 0;
    fade_freeze_master = 0;
    /* No fade-in anywhere (section 52): the native PS
     * original starts at immediate full volume, and the
     * user approved the sound-test form for the whole
     * game. */
    fade_gain = 127;
    fade_step = 0;
    route_a_diag[D_TARGET_PLAYS]++;
    route_a_diag[D_ACTIVE_TRACK] = (uint32_t)idx;
    route_a_diag[D_ACTIVE_OWNER] = (uint32_t)owner;
    route_a_diag[D_GENERATION] = generation;
    apply_pause();
    return 0;
}

static void cancel_pending(void)
{
    if (prefetch_active) route_a_diag[223]++;
    prefetch_active = 0;
    pending_track = -1;
    pending_owner = -1;
    pending_started = 0;
    loader_wanted = 0;
    resume_slots = 0;
    ra_cd_cancel(&cd_loader, ra_cd_hw_io());
    route_a_diag[D_CD_PENDING_TRACK] = 0xffffffffu;
}

/* Loader failure.  This runs in tick context, where calling
 * native Play is not known safe, so there is no automatic
 * native fallback here: retry the load twice (queue starvation
 * timeouts can clear), then give up silent with diag evidence.
 * Re-selecting the cue retries from Play. */
static unsigned pending_retries;
static void stream_fallback(void)
{
    route_a_diag[D_CD_FALLBACKS]++;
    if (!pending_started && pending_track >= 0 && pending_retries < 2u) {
        pending_retries++;
        /* Cancel the current load so the retry can actually
         * begin: drive_loader only begins from IDLE/ERROR, and
         * a start failure at head arrival leaves the loader in
         * LOADING with head_reported set, so merely setting
         * loader_wanted made the retry unreachable and froze
         * the pending track (TRIAL09).  Cancel settles through
         * CANCELLING if a chunk is in flight; the next drives
         * then re-begin and head fires again. */
        ra_cd_cancel(&cd_loader, ra_cd_hw_io());
        loader_wanted = 1;
        return;
    }
    if (player.playing) stop_stream();
    cancel_pending();
}

/* Which target track the native SEQ buffer currently holds, or
 * -1.  Play identifies the cue from this buffer, but a track
 * change while a stream is playing can reach us as a native
 * pause/fade/resume cycle with no Play for the new cue (the
 * TRIAL03 switch symptom: ~3s stop, then the previous track
 * resumed mid-song), or with Play arriving while the buffer
 * still holds the previous SEQ.  Polling the buffer in tick
 * catches the change once the new SEQ lands, whichever path
 * the native manager took.
 *
 * The whole-SEQ hash here is for event contexts only (Play,
 * resume).  TRIAL04 also called it every audio tick while a
 * stream played: 12-14KiB at ~20 cycles/byte is ~8.6ms of a
 * 16.7ms frame inside callback context, and the sound test
 * stopped accepting input once a track started.  The tick
 * therefore uses the incremental scan below instead. */
static int current_seq_track(void)
{
    uint32_t word0 = rd32(SEQ_BASE);
    if (word0 > 8u && word0 <= 49152u &&
        rd32(SEQ_BASE + 8u) == 0x53455170u /* pQES */)
        return ra_cue_match(ra_tracks, RA_TRACK_COUNT,
                            (const uint8_t *)(SEQ_BASE + 8u),
                            word0 - 8u);
    return -1;
}

/* Tick-side variant: hash at most RA_SEQ_SCAN_BUDGET bytes.
 * Returns a cfg index or -1 on a completed scan cycle, -2
 * while a cycle is in progress. */
static int scan_seq_track(void)
{
    uint32_t word0 = rd32(SEQ_BASE);
    if (word0 > 8u && word0 <= 49152u &&
        rd32(SEQ_BASE + 8u) == 0x53455170u /* pQES */)
        return ra_seq_scan_step(&seq_scan, ra_tracks,
                                RA_TRACK_COUNT,
                                (const uint8_t *)(SEQ_BASE + 8u),
                                word0 - 8u, RA_SEQ_SCAN_BUDGET);
    ra_seq_scan_reset(&seq_scan);
    return -1;
}

static void begin_pending_stream(int idx, int owner, int mode,
                                 int loops)
{
    watch_active = 0;
    if (player.playing && !fade_out_pending) stop_stream();
    if (pending_track == idx && !pending_started &&
        (prefetch_active ||
         cd_loader.state == RA_CD_LOADING ||
         cd_loader.state == RA_CD_DONE)) {
        /* Adopt the prefetch (or an identical pending load):
         * the cache frontier is kept, only ownership lands.
         * Identity was just verified by SEQ hash at Play, so
         * a prefetch keyed on the manager BGM byte cannot
         * start the wrong track.  drive_loader keys on at
         * once if the head is already resident. */
        prefetch_active = 0;
        pending_owner = owner;
        pending_mode = mode;
        pending_loops = loops;
        pending_retries = 0;
        user_paused = 0;
        if (cd_loader.state == RA_CD_IDLE ||
            cd_loader.state == RA_CD_ERROR)
            loader_wanted = 1;
        route_a_diag[221]++;
        route_a_diag[224] = route_a_diag[D_TICKS];
        route_a_diag[225] = cd_loader.slots_loaded;
        route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)idx;
        return;
    }
    {
        /* Same-track cache reuse: a stop cancels the pending
         * load but leaves the resident slot pairs in cache.
         * Re-selecting that track (sound-test replay, SS->PS
         * ->SS) starts from the resident head and resumes
         * loading at the frontier instead of re-reading. */
        uint32_t reuse = 0;
        pending_slot = choose_cache_slot(idx);
        if (cache_track[pending_slot] == idx &&
            cache_slots[pending_slot] >= RA_HEAD_SLOTS)
            /* TRIAL66: cap reuse at the head.  A frontier
             * claimed from a load that overlapped card /
             * generation work (boot options No.3) is not
             * trusted beyond the head: the rest is re-read
             * every selection under fresh-load supply
             * conditions (pipeline + queue-behind), while
             * the resident head still starts immediately.
             * Full reuse preserved any hole in the claimed
             * frontier forever (user: No.3 unchanged in
             * TRIAL65, normal after game-end title route
             * where no card access overlaps the load). */
            reuse = RA_HEAD_SLOTS;
        cancel_pending();
        pending_track = idx;
        pending_owner = owner;
        pending_mode = mode;
        pending_loops = loops;
        pending_started = 0;
        pending_retries = 0;
        user_paused = 0;
        loader_wanted = 1;
        resume_slots = reuse;
        if (reuse) route_a_diag[228]++;
        route_a_diag[491] = reuse;
    }
    cd_transition_hold = 1;
    cd_idle_drives = 0;
    route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)idx;
}

/* Prefetch poll (CD-drive context): when the manager BGM byte
 * changes to a target cue while no stream is playing, start
 * the loader immediately so the head read overlaps the native
 * fade gate and SEQ/VAB archive load instead of starting
 * after them at Play.  The byte is the SS record number
 * (measured: options 50, intermission 52, dialogue 53);
 * adoption at Play re-verifies identity by SEQ hash, and a
 * mismatch cancels through the normal pending path.  Issue
 * arbitration is unchanged: chunks still wait for a
 * continuously idle queue (TRIAL52), so prefetch cannot
 * insert itself into a generation load; it only removes the
 * Play-time registration delay and the idle-gap restart. */
static void prefetch_poll(void)
{
    uint8_t bgm = rd8(CONTROL + 0x148u);
    uint8_t load = rd8(CONTROL + 0x14au);
    int i;
    if (last_bgm_valid && bgm == last_bgm)
        return;
    last_bgm = bgm;
    last_bgm_valid = 1;
    if (!ra_toggle_route_ss(&source_toggle, 1) ||
        player.playing || pending_track >= 0 || watch_active ||
        io_depth > 0 || card_held || load == 0)
        return;
    for (i = 0; i < RA_TRACK_COUNT; i++) {
        if (ra_tracks[i].kind == 1 &&
            ra_tracks[i].ss_record == bgm) {
            pending_track = i;
            pending_owner = -1;
            pending_mode = 0;
            pending_loops = 0;
            pending_started = 0;
            pending_retries = 0;
            prefetch_active = 1;
            loader_wanted = 1;
            pending_slot = choose_cache_slot(i);
            resume_slots =
                cache_track[pending_slot] == i &&
                cache_slots[pending_slot] >= RA_HEAD_SLOTS
                    ? RA_HEAD_SLOTS : 0; /* TRIAL66 cap */
            route_a_diag[220]++;
            route_a_diag[226] = route_a_diag[D_TICKS];
            route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)i;
            return;
        }
    }
}

static void drive_loader(void)
{
    unsigned ev;
    /* Movie/card own the CD for new work, but an in-flight
     * chunk must still be polled to completion here: blocking
     * the tick leaves our queue slot occupied while native
     * synchronous reads spin on it (sync veneer timeouts and
     * a black-screen stall on options exit, TRIAL40).  The
     * caller sets hold_issue in that state, so no new chunk
     * is issued. */
    if (io_depth == 0 && !card_held && loader_wanted &&
        (cd_loader.state == RA_CD_IDLE ||
         cd_loader.state == RA_CD_ERROR) &&
        pending_track >= 0) {
        const struct ra_track_cfg *cfg = &ra_tracks[pending_track];
        ra_cd_hw_set_file(cfg->file_id);
        route_a_diag[D_CD_FILE_ID] = cfg->file_id;
        route_a_diag[D_CD_BEGINS] =
            ((uint32_t)pending_track << 16) |
            ((route_a_diag[D_CD_BEGINS] + 1u) & 0xffffu);
        /* The loader's sector offsets are container-relative:
         * hw passes offset*2048 to the native queue API, which
         * resolves it inside the RASALL.BIN file (ID 11). */
        if (ra_cd_begin_at(&cd_loader, cfg->container_offset_sectors,
                           cfg->file_sectors,
                           cfg->total_blocks, RA_SLOT_BLOCKS,
                           RA_HEAD_SLOTS, RA_CHUNK_SLOTS,
                           (uint8_t *)cache_base_for(pending_slot),
                           resume_slots) != 0) {
            route_a_diag[D_CD_ERRORS]++;
            stream_fallback();
            return;
        }
        loader_wanted = 0;
        resume_slots = 0;
        cache_cur = pending_slot;
        cache_track[cache_cur] = pending_track;
        pending_tick = route_a_diag[D_TICKS];
    }
    ev = ra_cd_tick(&cd_loader, ra_cd_hw_io());
    if (cache_track[cache_cur] >= 0)
        cache_slots[cache_cur] = cd_loader.slots_loaded;
    route_a_diag[D_CD_STATE] = (uint32_t)cd_loader.state;
    route_a_diag[D_CD_SLOTS_LOADED] = cd_loader.slots_loaded;
    route_a_diag[D_CD_CHUNKS] = cd_loader.chunks_issued;
    route_a_diag[D_CD_YIELDS] = cd_loader.yields;
    route_a_diag[D_CD_QUEUE] = ra_cd_hw_queue_state();
    route_a_diag[D_CD_MODE] = rd32(RA_ADDR_CD_HEADER + 0xcu);
    route_a_diag[D_CD_HEADER0] =
        (uint32_t)cd_loader.header[0] |
        ((uint32_t)cd_loader.header[1] << 8) |
        ((uint32_t)cd_loader.header[2] << 16) |
        ((uint32_t)cd_loader.header[3] << 24);
    if (player.playing && active_track == pending_track &&
        pending_started)
        sra_set_loaded(&player, generation, ra_cd_loaded_blocks(&cd_loader));
    if (ev & RA_CD_EV_HEAD) {
        route_a_diag[D_CD_HEAD_TICKS] =
            route_a_diag[D_TICKS] - pending_tick;
        route_a_diag[D_CD_HEAD_FNV] =
            ra_fnv1a((const uint8_t *)cache_base_for(cache_cur), 256u);
        if (pending_track >= 0 && !pending_started &&
            !ra_toggle_route_ss(&source_toggle, 1)) {
            /* Flipped to PS before the head arrived: do not
             * start; cancel so the loader settles. */
            cancel_pending();
        } else if (pending_track >= 0 && !pending_started &&
                   pending_owner < 0) {
            /* Prefetch head resident before Play; adoption
             * starts it.  Loading continues meanwhile. */
            route_a_diag[222]++;
        } else if (pending_track >= 0 && !pending_started &&
                   !(fade_out_pending && player.playing)) {
            /* Sound-test switch: hold the next start until
             * the fade-out tail finishes (TRIAL62); the
             * adoption branch below starts it on a later
             * drive once the tick has stopped the old
             * stream.  Loading continues meanwhile. */
            if (start_cached(pending_track, pending_owner,
                             ra_cd_loaded_blocks(&cd_loader)) == 0) {
                pending_started = 1;
                route_a_diag[227] = route_a_diag[D_TICKS];
            } else {
                route_a_diag[D_CD_ERRORS]++;
                route_a_diag[D_CD_START_FAILS]++;
                stream_fallback();
                return;
            }
        }
    }
    if (ev & RA_CD_EV_ERROR) {
        route_a_diag[D_CD_ERRORS]++;
        if (pending_track >= 0) stream_fallback();
        return;
    }
    /* Adoption / cache-reuse start: the head was already
     * resident when Play registered the pending stream, so
     * no head event will fire for it.  Key on here, in CD
     * drive context, on the first drive after registration. */
    if (pending_track >= 0 && !pending_started &&
        pending_owner >= 0 && loader_wanted &&
        cd_loader.slots_loaded >= RA_HEAD_SLOTS)
        route_a_diag[490]++; /* TRIAL65: adoption guard blocks */
    if (pending_track >= 0 && !pending_started &&
        pending_owner >= 0 && !loader_wanted &&
        cache_cur == pending_slot &&
        !(fade_out_pending && player.playing) &&
        cd_loader.slots_loaded >= RA_HEAD_SLOTS &&
        (cd_loader.state == RA_CD_LOADING ||
         cd_loader.state == RA_CD_DONE ||
         cd_loader.state == RA_CD_CANCELLING ||
         cd_loader.state == RA_CD_IDLE)) {
        if (!ra_toggle_route_ss(&source_toggle, 1)) {
            cancel_pending();
        } else if (start_cached(pending_track, pending_owner,
                                ra_cd_loaded_blocks(&cd_loader))
                   == 0) {
            pending_started = 1;
            route_a_diag[227] = route_a_diag[D_TICKS];
            route_a_diag[D_CD_HEAD_TICKS] =
                route_a_diag[D_TICKS] - pending_tick;
        } else {
            route_a_diag[D_CD_ERRORS]++;
            route_a_diag[D_CD_START_FAILS]++;
            stream_fallback();
        }
    }
}

/* TRIAL09 single change from the TRIAL05 base: drive the CD
 * loader from the native CD driver entry (main frame-loop
 * context, same callback table as every native queue user)
 * instead of the audio tick.  Tick-context issue raced the
 * queue API's slot allocator / pending-count update when the
 * tick interrupted main code inside that API (the switch-time
 * silence candidate).  hold_issue leaves one idle-queue frame
 * between a completion and the next issue, so native
 * synchronous reads (which return -1 unless the queue is
 * idle) keep a window -- the TRIAL06 options failure mode.
 * Everything else stays at TRIAL05: head 8, SEQ scan, no
 * fade hook, no prefetch, no manager short-circuit. */
extern void ra_voice_diag_poll(void);

/* Boot SYS load (section 52): the saved SS/PS selection only
 * reached the title through the options screen, whose exit
 * lands on the title menu where the demo timer does not run
 * (original behaviour), so no SS demo path existed.  Read
 * the SYS file once at the title, through the native load
 * handler the script uses on options entry, so the saved
 * selection applies from the PRESS START screen and the
 * demo included -- the stereo/mono scope, moved to the
 * first title BGM.  No SYS (or a corrupt one) leaves the
 * boot PS default untouched.
 *
 * Only the saved sound bit (config flags bit4) is applied,
 * read straight from the load buffer.  The native expand
 * handler copies the whole SYS payload (config struct, unit
 * and pilot tables, scenario state) into the game state;
 * running it at the title made "start" enter the saved
 * deployment-selection screen instead of protagonist setup
 * (F, 2026-12-20).  Options entry still runs the native
 * load/expand as before.  diag[242] attempts, [243] load
 * rc, [244] applied marker (0x6004) or reject reason,
 * [245] state byte before | after<<8, [246] flags word
 * after. */
static int boot_sys_done;
static void maybe_boot_sys_load(void)
{
    uint32_t state_ptr;
    uint8_t state_byte;
    int rc;
    if (boot_sys_done || !config_seen || io_depth > 0 ||
        card_held)
        return;
    /* Title BGM (No.1, SS record 49) actually playing: the
     * title generation loads have settled and the card
     * subsystem is up.  Runs before the critical section
     * below; the native card read blocks like it does in
     * script context. */
    if (rd8(CONTROL + 0x148u) != 49u ||
        rd8(CONTROL + 0x14bu) != 0x81u)
        return;
    boot_sys_done = 1;
    state_ptr = rd32(RA_ADDR_VM_OPERAND);
    if (!state_ptr) return;
    state_byte = rd8(state_ptr + 1u);
    route_a_diag[242]++;
    busy = 1;
    /* The byte is the script operand: bit7 and bits5-4 are
     * the bu%1d%1d card digits, low nibble the file slot
     * (0 = SYS).  At the title it holds unrelated script
     * data (measured 0xa1 -> bu12, load rc 0x5002), so set
     * it outright: bu00 first, then bu10 (card slot 2). */
    *(volatile uint8_t *)(state_ptr + 1u) = 0x00u;
    rc = ra_native_sys_load();
    route_a_diag[243] = (uint32_t)rc;
    if (rc == 0x5002) {
        *(volatile uint8_t *)(state_ptr + 1u) = 0x10u;
        rc = ra_native_sys_load();
        route_a_diag[243] |= (uint32_t)rc << 16;
    }
    if (rc == 0x6006) {
        /* Verified load: buffer 0x801c0000 holds the SYS
         * file.  Apply the expand handler's marker rule
         * (marker > 0xfe rejects) without expanding, then
         * mirror only flags bit4 into the live config word
         * and the manager mono byte (1 = SS selection);
         * sync_source_toggle picks the flip up from there,
         * including the title BGM re-request. */
        uint8_t marker = rd8(0x801c0000u +
                             RA_ADDR_SYS_MARKER_OFF);
        if (marker > 0xfeu) {
            route_a_diag[244] = 0x5002u;
        } else {
            uint32_t saved = rd32(0x801c0000u +
                                  RA_ADDR_SYS_FLAGS_OFF);
            uint32_t flags = rd32(CONFIG_FLAGS);
            flags = (flags & ~0x10u) | (saved & 0x10u);
            *(volatile uint32_t *)CONFIG_FLAGS = flags;
            *(volatile uint8_t *)MANAGER_MONO_BYTE =
                (saved & 0x10u) ? 0u : 1u;
            route_a_diag[244] = 0x6004u;
        }
    }
    *(volatile uint8_t *)(state_ptr + 1u) = state_byte;
    busy = 0;
    route_a_diag[245] = state_byte |
        ((uint32_t)rd8(state_ptr + 1u) << 8);
    route_a_diag[246] = rd32(CONFIG_FLAGS);
}

void ra_cd_drive_impl(void)
{
    int cookie;
    if (!initialized || busy) return;
    maybe_boot_sys_load();
    ra_voice_diag_poll();
    cookie = ra_native_enter();
    route_a_diag[D_DRIVE_COOKIE] = (uint32_t)cookie;
    busy = 1;
    route_a_diag[D_CD_DRIVES]++;
    if (!route_a_diag[D_TEXT_CHANGE_DRIVE_AT] &&
        rd32((uint32_t)sra_start + 12u) != 0x27bdffb8u)
        route_a_diag[D_TEXT_CHANGE_DRIVE_AT] =
            route_a_diag[D_CD_DRIVES];
    trace_sample();
    if (st_active && !st_restore_frames) {
        st_saved_selection = rd8(ST_SELECTION);
        route_a_diag[236] = (uint32_t)st_saved_selection + 1u;
    }
    if (flip_stop_pending) {
        flip_stop_pending = 0;
        if (prefetch_active) cancel_pending();
        if (player.playing) {
            /* Stop the voices only.  Freeing the ring and
             * cancelling the loader here (TRIAL46 form) froze
             * the options-exit title load when the options
             * BGM itself was streaming (TRIAL47, gate removed):
             * the in-flight chunk then errored behind the
             * native synchronous read.  Letting the loader
             * settle (issue held while native/card work runs)
             * and keeping the ring until the manager's own
             * stop/close releases it avoids that path. */
            stop_stream();
            route_a_diag[232]++;
        }
    }
    if (flip_rerequest_pending && io_depth == 0 && !card_held) {
        /* Re-request the current cue in the newly selected
         * source (user report: in-game config flip left
         * silence until the next cue).  The word sequence is
         * the native selection sequence the sound-test play
         * handler enqueues (cmd5 fade, cmd0 bgm, cmd1, cmd2,
         * cmd3 volume), proven in the SELECT-toggle form
         * (sections 36-37).  Volume rides the manager's
         * current L/R so in-game levels survive; the loop
         * word is the sound-test form.  Only while a cue is
         * actually playing (manager state 0x81) and the
         * manager queue has room for the five words. */
        unsigned bgm = rd8(CONTROL + 0x148u);
        unsigned queued = rd8(CONTROL + 0x149u);
        flip_rerequest_pending = 0;
        int target = 0, ti;
        for (ti = 0; ti < RA_TRACK_COUNT; ti++)
            if (ra_tracks[ti].kind == 1 &&
                ra_tracks[ti].ss_record == bgm)
                target = 1;
        if (rd8(CONTROL + 0x14bu) == 0x81u && bgm != 0 &&
            target && 63u - queued >= 6u) {
            unsigned vol_l = rd16(CONTROL + 0x144u);
            unsigned vol_r = rd16(CONTROL + 0x146u);
            if (vol_l > 127u) vol_l = 0x58u;
            if (vol_r > 127u) vol_r = 0x58u;
            /* Force the prefetch poll to see the re-request
             * as a fresh BGM byte change is unnecessary: the
             * native cmd0/cmd1 sequence reaches Play, which
             * registers the stream (SS) or plays native
             * (PS).  Drop any stale prefetch first. */
            if (prefetch_active) cancel_pending();
            last_bgm_valid = 0;
            ra_native_enqueue(0x0501007f);
            ra_native_enqueue((int)(bgm << 16));
            ra_native_enqueue(0x01000000);
            ra_native_enqueue(0x02000000);
            ra_native_enqueue((int)(0x03000000u |
                                    (vol_r << 8) | vol_l));
            route_a_diag[209]++;
            route_a_diag[211] = bgm |
                ((uint32_t)source_toggle.ss_enabled << 8);
        } else {
            route_a_diag[210]++;
        }
    }
    if (ra_cd_hw_queue_idle_now()) {
        if (cd_idle_drives < 100000) cd_idle_drives++;
    } else {
        cd_idle_drives = 0;
    }
    route_a_diag[239] = (uint32_t)cd_idle_drives;
    if (cd_transition_hold && cd_idle_drives >= 30) {
        /* Generation loads have settled: resume normal gaps. */
        cd_transition_hold = 0;
        route_a_diag[238]++;
    }
    /* TRIAL58: refill from the CD-drive context too.  The
     * audio tick is a main-loop callback; a text-advance
     * page generation / portrait load that blocks the main
     * thread past one ring slot (0.325s) collapses several
     * IRQ boundaries into the single latched flag, after
     * which the re-armed boundary sits behind the playhead
     * and refill desyncs (repeat = stops, overwrite of the
     * playing slot = speeds up; user report on TRIAL57).
     * The CD driver entry runs in the same main contexts
     * that issue native loads, so servicing refill here --
     * and in the sync-read wait regardless of loader state
     * -- narrows the starvation window to blocks that run
     * neither callback.  The IRQ flag is still consumed
     * exactly once per boundary by whichever context polls
     * first. */
    service_refill(2);
    prefetch_poll();
    /* Queue-behind head issue (section 46).  Waiting for a
     * fully idle queue starved the prefetch loader for the
     * whole generation load sequence (ep34 dialogue: no
     * chunk issued for 137 ticks after the BGM byte
     * changed, start 427 ticks after the fade command,
     * idle gap 8 or 30 made no difference because the queue
     * never idles during generation).  Until the stream
     * has started and the frontier is 48 slots (15.6 s)
     * ahead, a chunk is appended behind the native
     * requests already queued; native work ahead of it
     * still runs first, and the sync-read veneer waits for
     * a fully idle queue, so the chunk delays a native
     * synchronous read instead of dropping it (the TRIAL52
     * failure mode).  After that, supply returns to
     * idle-queue-only issue with an 8-drive gap. */
    {
        /* TRIAL65: queue-behind by lead over the copy
         * position, not absolute frontier.  A same-track
         * cache reuse starting at >=48 slots (No.3 after
         * the options screen) otherwise loses queue-behind
         * supply from the first frame.  While behind and
         * the frontier is still under 48 slots, pipeline
         * up to 4 chunks: the interrupt-message voice
         * (XA) otherwise slips between single-flight
         * chunks and delays head arrival until the voice
         * ends, then starves the ring mid-voice.  Four
         * chunks queued at once put the voice behind a
         * 32-slot (10.4 s) frontier.  Section 46 pipeline
         * underruns were generation-backlog starvation at
         * pipeline 2 / frontier 16; re-verify dialogue. */
        uint32_t copied_slots = player.playing
            ? (uint32_t)(player.abs_copied / RA_SLOT_BLOCKS) : 0;
        int behind = pending_track >= 0 &&
                     (!pending_started ||
                      cd_loader.slots_loaded <= copied_slots + 48u);
        if (pending_track >= 0 && pending_started &&
            cd_loader.slots_loaded > copied_slots) {
            uint32_t lead = cd_loader.slots_loaded - copied_slots;
            if (!route_a_diag[492] || lead < route_a_diag[492])
                route_a_diag[492] = lead;
        }
        ra_cd_hw_set_queue_behind(behind);
        cd_loader.max_flight =
            (behind && cd_loader.slots_loaded < 48u) ? 4 : 1;
        if (behind && cd_loader.in_flight < 2 &&
            io_depth == 0 && !card_held &&
            !ra_cd_hw_queue_idle_now())
            route_a_diag[234]++;
        cd_loader.hold_issue =
            cd_loader.in_flight >= cd_loader.max_flight ||
            io_depth > 0 || card_held ||
            (!behind && cd_idle_drives < 8);
    }
    drive_loader();
    cd_loader.hold_issue = 0;
    busy = 0;
    if (cookie == 1) ra_native_leave();
}

/* Synchronous-read veneer target: wait only for our own chunk.
 * Bounded spin; if the queue driver runs in the caller's own
 * context the chunk cannot progress and the bound expires,
 * leaving the native -1 behaviour unchanged (diag shows it). */
void ra_sync_wait_impl(void)
{
    unsigned spin;
    uint32_t start_tick, last_step_tick;
    if (!initialized || busy) return;
    /* TRIAL58: service refill even when our loader is done
     * or idle.  The old gate returned before the spin when
     * no chunk was active, so a native synchronous read
     * (portrait/text load on text advance) blocked the main
     * thread -- and with it the audio tick -- while the
     * ring played on unrefilled. */
    if (!ra_cd_hw_our_slot_active() &&
        cd_loader.state != RA_CD_LOADING &&
        cd_loader.state != RA_CD_CANCELLING) {
        busy = 1;
        service_refill(0);
        busy = 0;
        return;
    }
    if (ra_cd_hw_queue_idle_now()) {
        busy = 1;
        service_refill(0);
        busy = 0;
        return;
    }
    route_a_diag[D_SYNC_WAITS]++;
    route_a_diag[241]++;
    /* Spinning alone deadlocks: the CD driver step that would
     * complete our chunk runs in the main frame loop, which is
     * blocked inside this synchronous read (options exit to
     * title froze black with our slot in flight and a native
     * request pending behind it, TRIAL40/41).  Advance the
     * native driver ourselves, polling the loader with issue
     * held so no new chunk is queued ahead of the native
     * read.  Wait for the queue to be fully idle, not just for
     * our slot to finish: the native synchronous read returns
     * -1 unless the driver is back in state 2 with nothing
     * pending, and callers that ignore the result drop the
     * load (TRIAL51 options background corruption, reproduced
     * TRIAL52; the old wait returned on slot completion while
     * the queue was still busy).  Step the driver at most once
     * per audio tick instead of every spin iteration: the old
     * form stepped it thousands of times per wait, far outside
     * its frame-callback contract.  diag[231] counts driver
     * steps taken here. */
    start_tick = route_a_diag[D_TICKS];
    last_step_tick = start_tick - 1u;
    for (spin = 0; spin < 4000000u; spin++) {
        uint32_t tick;
        /* The audio tick is a main-loop callback and does not
         * run while this spin blocks the main thread, so ring
         * refill starved for the whole generation load and the
         * 1.3s ring repeated audibly (TRIAL52 user report:
         * repeat behind the options screen, persisting over
         * SS/PS flips because the flip stop also needs the
         * tick/CD drive).  Poll the SPU IRQ flag and refill
         * here; the flag latches at each slot boundary
         * regardless of tick supply.  diag[240] counts slots
         * refilled from this path. */
        if (!busy) {
            busy = 1;
            service_refill(0);
            busy = 0;
        }
        if (ra_cd_hw_queue_idle_now()) {
            cd_idle_drives = 0;
            return;
        }
        tick = route_a_diag[D_TICKS];
        if (tick - start_tick > 900u) break;
        if (tick != last_step_tick || (spin & 0x3fffu) == 0x3fffu) {
            last_step_tick = tick;
            ra_native_cd_driver_step();
            route_a_diag[231]++;
            busy = 1;
            cd_loader.hold_issue = 1;
            drive_loader();
            cd_loader.hold_issue = 0;
            busy = 0;
        }
    }
    route_a_diag[D_SYNC_TIMEOUTS]++;
}

int ra_init_impl(void)
{
    volatile uint8_t *p;
    unsigned i;
    for (p = __bss_start; p < __bss_end; p++) *p = 0;
    active_owner = -1;
    active_track = -1;
    ra_toggle_init(&source_toggle, RA_SS_DEFAULT);
    route_a_ss_enabled = source_toggle.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
    master_l = master_r = 127;
    player_vol = 0x3fffu;
    sra_init(&player, RA_RING_BLOCKS, RA_SLOT_BLOCKS);
    ra_spu_init(&spu, (volatile uint16_t *)0x1f801c00u,
                (volatile uint32_t *)0x1f8010c0u, RA_USE_DMA);
    spu.poll_limit = 20000u;
    ra_cd_init(&cd_loader);
    /* A chunk queued behind native generation loads can take
     * far longer than the loader model's 600-tick timeout
     * (measured TRIAL52: CD_ERRORS during options re-entry).
     * Timing out abandons the in-flight chunk in the native
     * queue; the retry then queues a second resident chunk
     * whose DMA lands under the new load.  Never time out in
     * the resident: a genuinely stuck chunk leaves the stream
     * silent, which the bounded sync-read wait still protects
     * native loads from. */
    cd_loader.timeout_ticks = 360000u;
    pending_track = -1;
    pending_owner = -1;
    route_a_diag[D_CD_PENDING_TRACK] = 0xffffffffu;
    {
        int have_stream = 0;
        for (i = 0; i < RA_TRACK_COUNT; i++) {
            struct sra_track track;
            if (ra_tracks[i].kind == 1) {
                if (ra_tracks[i].total_blocks <=
                        ra_tracks[i].intro_blocks ||
                    !ra_tracks[i].pitch ||
                    ra_tracks[i].pitch > 0x3fffu ||
                    ra_tracks[i].file_id != RA_CONTAINER_FILE_ID)
                    return 0;
                have_stream = 1;
            } else if (parse_ras(&ra_tracks[i], &track) != 0) {
                return 0;
            }
        }
        if (have_stream) {
            /* Point the one unused native file ID at the
             * container file before the CD driver's initial
             * search pass caches location/size.  Only claim the
             * ID if its name entry is still the empty string and
             * its RAM-archive pointer is -1 (CD file), as
             * analysed.  Every stream track shares this ID; the
             * per-track sector offset selects the RAS2 inside
             * the container. */
            uint32_t id = RA_CONTAINER_FILE_ID;
            volatile uint32_t *name_slot =
                (volatile uint32_t *)(RA_ADDR_FILE_NAME_TABLE + id * 4u);
            volatile uint32_t *ram_slot =
                (volatile uint32_t *)(RA_ADDR_FILE_RAM_TABLE + id * 4u);
            if (*ram_slot == 0xffffffffu && *name_slot &&
                *(const uint8_t *)*name_slot == 0) {
                *name_slot = (uint32_t)ra_container_name;
                route_a_diag[D_NAME_INJECT] = 1u | (id << 8);
            }
        }
    }
#ifdef RA_SOUNDSELECT57
    { extern void ra_soundselect_init(void); ra_soundselect_init(); }
#endif
    initialized = 1;
    route_a_diag[D_INIT] = 1;
    sample_text_word(D_TEXT_WORD_INIT);
    route_a_diag[D_ACTIVE_TRACK] = 0xffffffffu;
    route_a_diag[D_ACTIVE_OWNER] = 0xffffffffu;
    return 1;
}

void ra_play_impl(int owner, int mode, int loops)
{
    int cookie, idx = -1;
    uint32_t word0 = rd32(SEQ_BASE);
    uint32_t buf_size = 0, buf_hash = 0;
    route_a_diag[D_PLAYS]++;
    if (route_a_diag[D_PLAYS] == 1)
        sample_text_word(D_TEXT_WORD_PLAY);
    sample_text_word(D_TEXT_WORD_PLAY_LAST);
    if (word0 > 8u && word0 <= 49152u &&
        rd32(SEQ_BASE + 8u) == 0x53455170u /* pQES */) {
        buf_size = word0 - 8u;
        buf_hash =
            ra_fnv1a((const uint8_t *)(SEQ_BASE + 8u), word0 - 8u);
        route_a_diag[D_SEQ_SIZE] = buf_size;
        route_a_diag[D_SEQ_HASH] = buf_hash;
        idx = ra_cue_match(ra_tracks, RA_TRACK_COUNT,
                           (const uint8_t *)(SEQ_BASE + 8u), word0 - 8u);
    }
    route_a_diag[D_PLAY_IDX] = (uint32_t)idx;
    sync_source_toggle();
    /* SS/PS scope matches stereo/mono: once the config is
     * loaded, every matched cue follows the setting, with no
     * scene gate (options-menu BGM archive 46 included).
     * The TRIAL46 archive-46 native gate was removed for
     * this; the remaining freeze mitigations (pending-loader
     * cancel on stop/close, in-flight chunk poll during
     * movie/card, native CD step during sync waits, stream
     * stop on SS->PS flip) stay in place. */
    if (!ra_toggle_route_ss(&source_toggle, idx >= 0) ||
        !valid_owner(owner)) {
        if (idx >= 0 &&
            !ra_toggle_route_ss(&source_toggle, 1))
            route_a_diag[D_TOGGLE_NATIVE_PLAYS]++;
        cookie = ra_native_enter();
        busy = 1;
        /* Unidentified cue while SS is effective: the new SEQ
         * may not have landed yet (the TRIAL10 NO.1->NO.10
         * switch classified native and the native SEQ played
         * silently under the fade; in the NO.10-first order the
         * manager stops the stream before Play, so gating the
         * watch on a playing/pending stream misses it).  Arm
         * unconditionally: the decision logic makes it safe for
         * genuine native cues -- an already-landed native SEQ
         * never changes the buffer (timeout clear), a landing
         * native SEQ changes it to a non-target (clear), and
         * only a change to a target cue is followed.  A
         * toggle-OFF Play never arms it: SS ineffective means
         * native is the requested source. */
        if (idx < 0 && valid_owner(owner) &&
            ra_toggle_route_ss(&source_toggle, 1)) {
            watch_active = 1;
            watch_owner = owner;
            watch_mode = mode;
            watch_loops = loops;
            watch_snap_size = buf_size;
            watch_snap_hash = buf_hash;
            watch_deadline_tick =
                route_a_diag[D_TICKS] + RA_WATCH_WINDOW_TICKS;
            route_a_diag[D_WATCH_SETS]++;
            route_a_diag[D_WATCH_SNAP_SIZE] = buf_size;
            route_a_diag[D_WATCH_SNAP_HASH] = buf_hash;
        }
        /* A native Play supersedes any playing stream, including
         * when the toggle was flipped OFF mid-track: the switch
         * lands here, at the next track start, not at flip time.
         * Exception: an unidentified cue with SS effective may
         * still land as the prefetched target (watch above);
         * keep the prefetch for adoption, and cancel it when
         * the watch expires or clears in the tick. */
        if (player.playing) stop_stream();
        if (!(idx < 0 && prefetch_active &&
              ra_toggle_route_ss(&source_toggle, 1)))
            cancel_pending();
        busy = 0;
        if (cookie == 1) ra_native_leave();
        route_a_diag[D_NATIVE_PLAYS]++;
        ra_native_play(owner, mode, loops);
        return;
    }
    if (ra_tracks[idx].kind == 1) {
        /* Register and return; tick drives the loader and keys
         * on at head arrival.  Play never blocks on CD. */
        cookie = ra_native_enter();
        busy = 1;
        begin_pending_stream(idx, owner, mode, loops);
        busy = 0;
        if (cookie == 1) ra_native_leave();
        return;
    }
    {
        struct sra_track track;
        uint16_t vol_l = rd16(CONTROL + 0x144u);
        uint16_t vol_r = rd16(CONTROL + 0x146u);
        cookie = ra_native_enter();
        busy = 1;
        assert_reservation();
        if (!voices_latched || parse_ras(&ra_tracks[idx], &track) != 0)
            goto fallback;
        if (!ring_addr) {
            int addr = ra_native_spu_malloc((int)(RA_RING_BLOCKS * 32u));
            if (addr < 0x1010 || (addr & 15) ||
                (uint32_t)addr + RA_RING_BLOCKS * 32u > 512u * 1024u) {
                route_a_diag[D_MALLOC_FAILS]++;
                goto fallback;
            }
            ring_addr = (uint32_t)addr;
            route_a_diag[D_RING_ADDR] = ring_addr;
        }
        (void)ensure_sensor(); /* fallback: tick guard */
        if (vol_l <= 127u) master_l = vol_l;
        if (vol_r <= 127u) master_r = vol_r;
        route_a_diag[D_MASTER_VOL] = master_l | (master_r << 8);
        if (player.playing) stop_stream();
            user_paused = 0;
        prefill_wait = 1;
        if (sra_start(&player, &track, track.total_blocks, make_io(),
                      &generation) != SRA_OK) {
            prefill_wait = 0;
            route_a_diag[D_FAULTS]++;
            goto fallback;
        }
        prefill_wait = 0;
        active_owner = owner;
        active_track = idx;
        route_a_diag[D_TARGET_PLAYS]++;
        route_a_diag[D_ACTIVE_TRACK] = (uint32_t)idx;
        route_a_diag[D_ACTIVE_OWNER] = (uint32_t)owner;
        route_a_diag[D_GENERATION] = generation;
        busy = 0;
        if (cookie == 1) ra_native_leave();
        return;
    fallback:
        busy = 0;
        if (cookie == 1) ra_native_leave();
        route_a_diag[D_NATIVE_PLAYS]++;
        ra_native_play(owner, mode, loops);
    }
}

void ra_stop_impl(int owner)
{
    int cookie = ra_native_enter();
    busy = 1;
    if (watch_active && owner == watch_owner) {
        watch_active = 0;
        route_a_diag[D_WATCH_CLEARS]++;
    }
    if (player.playing && owner == active_owner) {
        stop_stream();
        free_ring();
    }
    if (owner == pending_owner) {
        cancel_pending();
        if (!player.playing) free_ring();
    }
    busy = 0;
    if (cookie == 1) ra_native_leave();
    ra_native_stop(owner);
}

void ra_close_impl(int owner)
{
    int cookie = ra_native_enter();
    busy = 1;
    if (player.playing && owner == active_owner) {
        stop_stream();
        free_ring();
    }
    if (owner == pending_owner) {
        cancel_pending();
        if (!player.playing) free_ring();
    }
    busy = 0;
    if (cookie == 1) ra_native_leave();
    ra_native_close(owner);
}

void ra_pause_impl(int owner)
{
    route_a_diag[D_PAUSE_CALLS]++;
    if (owner == pending_owner && !pending_started) {
        user_paused = 1;
    } else if (player.playing && owner == active_owner) {
        int cookie = ra_native_enter();
        busy = 1;
        user_paused = 1;
        apply_pause();
        busy = 0;
        if (cookie == 1) ra_native_leave();
    } else {
        ra_native_pause(owner);
    }
}

void ra_resume_impl(int owner)
{
    route_a_diag[D_RESUME_CALLS]++;
    if (owner == pending_owner && !pending_started) {
        user_paused = 0;
    } else if (player.playing && owner == active_owner &&
               ra_toggle_route_ss(&source_toggle,
                                     1)) {
        /* A track change can arrive as pause/fade/resume with
         * the new SEQ already in the buffer and no Play for
         * the new cue (TRIAL03 switch symptom).  Identify the
         * buffer once here -- event context, not per tick --
         * and follow it instead of resuming the old stream. */
        int seq_idx = current_seq_track();
        route_a_diag[D_SEQ_TRACK] = (uint32_t)seq_idx;
        if (seq_idx >= 0 && ra_tracks[seq_idx].kind == 1 &&
            seq_idx != active_track && seq_idx != pending_track) {
            int cookie = ra_native_enter();
            busy = 1;
            route_a_diag[D_RESUME_SWITCHES]++;
            begin_pending_stream(seq_idx, owner, pending_mode,
                                 pending_loops);
            busy = 0;
            if (cookie == 1) ra_native_leave();
            return;
        }
        {
            int cookie = ra_native_enter();
            busy = 1;
            user_paused = 0;
            apply_pause();
            busy = 0;
            if (cookie == 1) ra_native_leave();
        }
    } else if (player.playing && owner == active_owner) {
        int cookie = ra_native_enter();
        busy = 1;
        user_paused = 0;
        apply_pause();
        busy = 0;
        if (cookie == 1) ra_native_leave();
    } else {
        ra_native_resume(owner);
    }
}

/* Fade hooks at the manager's crescendo (cmd5 fade-out) and
 * decrescendo (cmd6 fade-in) call sites.  Args are (owner,
 * volume, frames).  A cmd5 for the playing stream's owner
 * fades it out (in-game: native frame count capped;
 * sound test: short fixed step, TRIAL61) and the tick
 * stops it at gain zero; a cmd5 for a pending (still
 * loading) stream cancels the load.  This
 * covers the stop button (cmd5 with no follow-up), next
 * track start (cmd5 -> load -> Play) and leaving the sound
 * select to the options.  The native call always runs with
 * the original args, so PS/native fade is unchanged.
 * diag[188]=fade-out calls, [189]=fade-in calls,
 * [191]=last frame count, [229]=immediate stops at cmd5,
 * [230]=last immediate-stop tick.  diag[192..207] keeps the
 * last four fade-out calls (tick, owner+1 | playing<<8 |
 * (active_owner+1)<<16, vol, frames). */
void ra_fade_out_impl(int owner, int vol, int frames)
{
    unsigned slot = 192u + (route_a_diag[188] & 3u) * 4u;
    route_a_diag[slot] = route_a_diag[D_TICKS];
    route_a_diag[slot + 1u] =
        (uint32_t)(owner + 1) | (player.playing ? 0x100u : 0u) |
        ((uint32_t)(active_owner + 1) << 16);
    route_a_diag[slot + 2u] = (uint32_t)vol;
    route_a_diag[slot + 3u] = (uint32_t)frames;
    route_a_diag[188]++;
    route_a_diag[191] = (uint32_t)frames;
    if ((player.playing && owner == active_owner) ||
        (pending_track >= 0 && !pending_started &&
         owner == pending_owner) ||
        (watch_active && owner == watch_owner)) {
        int cookie = ra_native_enter();
        busy = 1;
        if (watch_active && owner == watch_owner) {
            watch_active = 0;
            route_a_diag[D_WATCH_CLEARS]++;
        }
        if (player.playing && owner == active_owner) {
            /* Short fade-out everywhere (section 52, user
             * approved the TRIAL62 sound-test form for the
             * whole game), step
             * -3/tick from gain 127 = ~43 ticks (~0.72s),
             * about half the native PS 88-tick silence
             * arrival (section 49) but long enough to hear
             * as a fade.  TRIAL61 used -6/tick (~22 ticks)
             * on top of the native manager-volume decay
             * and the user heard no fade at all; the master
             * is frozen for the duration (fade_freeze_master)
             * so fade_gain is the only attenuation: -6dB at
             * ~21 ticks, -20dB at ~38 ticks.  No fade-in
             * anywhere in the sound test: starts stay at
             * immediate full volume, as native.  The tick
             * stops the stream and frees the ring at gain
             * zero, and drive_loader holds the next track's
             * start until then so a fast cache-resident
             * head does not cut the tail.  Cancel the
             * pending loader now so it does not issue CD
             * chunks against the following native load
             * (options-exit freeze, TRIAL40); the resident
             * cache is retained. */
            fade_step = -3;
            fade_out_pending = 1;
            fade_freeze_master = 1;
            if (owner == pending_owner) cancel_pending();
            route_a_diag[229]++;
            route_a_diag[230] = route_a_diag[D_TICKS];
        } else if (pending_track >= 0 && !pending_started &&
                   owner == pending_owner) {
            cancel_pending();
            if (!player.playing) free_ring();
            route_a_diag[229]++;
            route_a_diag[230] = route_a_diag[D_TICKS];
        }
        cd_transition_hold = 1;
        cd_idle_drives = 0;
        busy = 0;
        if (cookie == 1) ra_native_leave();
        /* The native SEQ of the same cue is still loaded
         * under the stream; when the stream stops instantly
         * it becomes audible at full volume until the fade
         * counter catches up (previous track bleeding into
         * the switch).  Zero the native owner volume here;
         * the next Play's volume command restores it. */
        ra_native_volume(owner, 0, 0);
        route_a_diag[235]++;
    }
    ra_native_crescendo(owner, vol, frames);
}

void ra_fade_in_impl(int owner, int vol, int frames)
{
    /* No SS fade-in either: the stream starts at full volume
     * at head arrival.  Native decrescendo runs unchanged. */
    (void)owner;
    route_a_diag[189]++;
    route_a_diag[191] = (uint32_t)frames;
    ra_native_decrescendo(owner, vol, frames);
}

void ra_volume_impl(int owner, int left, int right)
{
    ra_native_volume(owner, left, right);
    if (((player.playing && owner == active_owner) ||
         owner == pending_owner) && left >= 0 &&
        left <= 127 && right >= 0 && right <= 127) {
        master_l = (uint16_t)left;
        master_r = (uint16_t)right;
        route_a_diag[D_MASTER_VOL] = master_l | (master_r << 8);
        apply_volume();
    }
}

void ra_all_key_off_impl(int unused)
{
    int cookie = ra_native_enter();
    busy = 1;
    if (player.playing) stop_stream();
    /* A prefetch has no owner yet and is not a playing cue;
     * the manager's all-key-off during its load sequence
     * must not cancel it (TRIAL58 first build: both
     * prefetches were cancelled before Play, adoptions 0,
     * and only cache reuse saved the head). */
    if (!prefetch_active) cancel_pending();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    /* Native SsUtAllKeyOff skips reserved-mask voices (verified in
     * disassembly), so the reserved pair survives it. */
    ra_native_all_key_off(unused);
}

/* Blocking movie/card IO: pause the stream, run native, resume.
 * Card access outside these wrappers is caught by the tick poll of
 * the card state word. */
static void io_begin(void)
{
    int cookie = ra_native_enter();
    busy = 1;
    io_depth++;
    route_a_diag[D_IO_PAUSES]++;
    apply_pause();
    busy = 0;
    if (cookie == 1) ra_native_leave();
}

static void io_end(void)
{
    int cookie = ra_native_enter();
    busy = 1;
    if (io_depth > 0) io_depth--;
    apply_pause();
    busy = 0;
    if (cookie == 1) ra_native_leave();
}

int ra_movie_play_impl(int id, int skippable)
{
    int rc;
    movie_depth++;
    io_begin();
    rc = ra_native_movie(id, skippable);
    if (movie_depth > 0) movie_depth--;
    io_end();
    return rc;
}

int ra_save_silent_impl(void)
{
    int rc;
    io_begin();
    rc = ra_native_save();
    io_end();
    return rc;
}

int ra_directory_silent_impl(int port, int slot)
{
    int rc;
    io_begin();
    rc = ra_native_directory(port, slot);
    io_end();
    return rc;
}

/* Audio tick tail (after native SEQ processing and Flush): poll
 * the SPU IRQ flag for slot completion and refill; poll card
 * state and control volume.  The tick scheduler runs only as a
 * watchdog/fallback if the IRQ flag never fires.  Open-loop tick
 * counting alone (TRIAL04/05) repeats one ring lap (1.3003s)
 * every time the estimate lag crosses the three-slot slack:
 * the user's video alignment shows exactly that, every ~9.5s,
 * i.e. an effective tick supply ~13% below nominal in the
 * sound-test screen on their Android DuckStation.  The IRQ flag
 * latches, so busy-skipped ticks no longer lose completions.
 * LSAX is sampled for diagnostics only: TRIAL03 gated refill on
 * its readback and the ring repeated, because rewriting LSAX
 * latches it against loop-start updates until the next key-on
 * (PSXSPX SPU chapter; DuckStation ignore_loop_address). */
void ra_tick_impl(void)
{
    uint32_t card;
    if (!initialized) return;
    route_a_diag[D_TICKS]++;
    if (!route_a_diag[D_TEXT_CHANGE_TICK] &&
        rd32((uint32_t)sra_start + 12u) != 0x27bdffb8u) {
        route_a_diag[D_TEXT_CHANGE_TICK] = route_a_diag[D_TICKS];
        route_a_diag[D_TEXT_CHANGE_PLAYS] = route_a_diag[D_PLAYS];
        route_a_diag[D_TEXT_CHANGE_DRIVES] =
            route_a_diag[D_CD_DRIVES];
        route_a_diag[D_TEXT_CHANGE_WORD] =
            rd32((uint32_t)sra_start + 12u);
    }
    /* Sync the options "sound" bit; never act on the toggle
     * here, so a mid-track flip leaves the stream playing. */
    sync_source_toggle();
    if (fade_step != 0) {
        fade_gain += fade_step;
        if (fade_gain >= 127) { fade_gain = 127; fade_step = 0; }
        if (fade_gain <= 0) {
            fade_gain = 0; fade_step = 0;
            if (fade_out_pending) {
                fade_out_pending = 0;
                fade_freeze_master = 0;
                if (player.playing) { stop_stream(); free_ring(); }
                fade_gain = 127;
            }
        }
        route_a_diag[239] = (uint32_t)fade_gain;
    }
    assert_reservation();
    if (busy) {
        /* TRIAL69: busy is held across long native calls in
         * the Play/stop/load hooks, and the CD-drive entry
         * also returns early while busy, so gating refill on
         * busy stopped every poll context for the duration
         * of those calls -- exactly the polling stop that
         * collapses IRQ boundaries.  The tick still runs;
         * let it poll/refill even while busy.  service_refill
         * carries its own reentrancy guard, so a tick that
         * interrupts a refill already in progress only asks
         * for a re-poll instead of racing it. */
        service_refill(1);
        return;
    }
    card = rd32(CARD_STATE);
    {
        int held = (card == 1u || card == 3u);
        if (held != card_held) {
            card_held = held;
            if (held) route_a_diag[D_CARD_PAUSES]++;
            apply_pause();
        }
    }
    {
        int cookie = ra_native_enter();
        busy = 1;
        /* Unidentified-Play watch: the stream was already
         * stopped by the native branch, so the playing-only
         * scan below can never see the new SEQ land.  Poll the
         * buffer incrementally; an invalid buffer is a load in
         * flight, not a landed native cue, so it only expires.
         * On follow, stop the native SEQ for that owner first:
         * it is playing (silently, under the fade) and would
         * sound alongside the stream once volume returns. */
        if (watch_active &&
            ra_toggle_route_ss(&source_toggle, 1)) {
            uint32_t word0 = rd32(SEQ_BASE);
            int expired =
                route_a_diag[D_TICKS] >= watch_deadline_tick;
            if (word0 > 8u && word0 <= 49152u &&
                rd32(SEQ_BASE + 8u) == 0x53455170u) {
                int seq_idx = scan_seq_track();
                if (seq_idx != -2) {
                    enum ra_watch_decision d = ra_watch_decide(
                        watch_snap_size, watch_snap_hash,
                        word0 - 8u, seq_scan.hash, seq_idx,
                        expired);
                    if (d == RA_WATCH_FOLLOW &&
                        ra_tracks[seq_idx].kind == 1 &&
                        valid_owner(watch_owner)) {
                        int owner = watch_owner;
                        int mode = watch_mode;
                        int loops = watch_loops;
                        route_a_diag[D_WATCH_FOLLOWS]++;
                        route_a_diag[D_WATCH_FOLLOW_IDX] =
                            (uint32_t)seq_idx;
                        route_a_diag[D_WATCH_NATIVE_STOPS]++;
                        ra_native_stop(owner);
                        begin_pending_stream(seq_idx, owner, mode,
                                             loops);
                    } else if (d != RA_WATCH_WAIT) {
                        watch_active = 0;
                        if (prefetch_active) cancel_pending();
                        route_a_diag[D_WATCH_CLEARS]++;
                        if (expired)
                            route_a_diag[D_WATCH_TIMEOUTS]++;
                    }
                }
            } else if (expired) {
                watch_active = 0;
                if (prefetch_active) cancel_pending();
                route_a_diag[D_WATCH_CLEARS]++;
                route_a_diag[D_WATCH_TIMEOUTS]++;
            }
        } else if (watch_active) {
            /* Toggle flipped OFF while watching: native is now
             * the requested source; do not follow. */
            watch_active = 0;
            route_a_diag[D_WATCH_CLEARS]++;
        }
        /* Track-change detection the Play hook can miss (see
         * current_seq_track): if the SEQ buffer now holds a
         * different target track than the one playing or
         * loading, the native manager has moved on; follow it
         * instead of resuming the previous stream. */
        /* Only while a stream is actually playing: during a
         * pending load the SEQ buffer may still hold the
         * previous track, which must not switch us back. */
        if (player.playing &&
            ra_toggle_route_ss(&source_toggle, 1)) {
            int seq_idx = scan_seq_track();
            if (seq_idx != -2) {
                route_a_diag[D_SEQ_TRACK] = (uint32_t)seq_idx;
                route_a_diag[D_SEQ_SCANS]++;
            }
            if (seq_idx >= 0 && ra_tracks[seq_idx].kind == 1 &&
                seq_idx != active_track &&
                seq_idx != pending_track) {
                int owner = active_owner >= 0 ? active_owner
                                              : pending_owner;
                if (valid_owner(owner)) {
                    route_a_diag[D_SEQ_SWITCHES]++;
                    begin_pending_stream(seq_idx, owner,
                                         pending_mode, pending_loops);
                }
            }
        }
        busy = 0;
        if (cookie == 1) ra_native_leave();
    }
    service_refill(1);
}

/* Ring refill service, shared by the audio tick (1), the
 * synchronous-read wait spin (0, see ra_sync_wait_impl) and
 * the CD-drive entry (2).  Only the tick advances the tick
 * scheduler; the other contexts run the IRQ-flag path only,
 * because the tick count does not advance while the main
 * thread spins or drives CD work. */
static volatile int refill_active;
static volatile int refill_repoll;
static void service_refill_inner(int from_tick);
static void service_refill(int from_tick)
{
    if (refill_active) {
        refill_repoll = 1;
        return;
    }
    refill_active = 1;
    do {
        refill_repoll = 0;
        service_refill_inner(from_tick);
    } while (refill_repoll);
    refill_active = 0;
}

/* Poll the sensor LSAX and refresh the completed-slot
 * bound.  Re-keys the sensor before its sample ends,
 * folding the entered index into the base; the re-key poll
 * delay only makes the bound lag the playhead.  If polls
 * stall past the sample end instead, LSAX wraps
 * (end+repeat) and one sample is folded into the base so
 * the bound never regresses.  Watchdog:
 * if the index never advances while IRQ hits keep arriving
 * (LSAX latch semantics, stolen voice), declare the sensor
 * dead and let the tick guard take over rather than
 * freezing refill.  A healthy sensor advances every slot,
 * and extra-hit bursts advance hits at most a few slots
 * ahead of the index, so the 16-hit window cannot
 * false-fire on the doubling pattern itself. */
static void sensor_poll(void)
{
    int idx;
    if (!sensor_active || sensor_dead) return;
    idx = ra_sensor_slot_index(ra_spu_repeat_addr(&spu,
                                                  sensor_voice),
                               sensor_addr,
                               RA_SENSOR_SLOT_BYTES,
                               RA_SENSOR_SLOTS);
    if (idx >= 0 && (unsigned)idx != sensor_index) {
        unsigned fold;
        sensor_last_change_hits = irq_hits_track;
        /* Wrap (see ra_sensor_wrap_fold): polls stalled past
         * the sample end (end+repeat) while the re-key at
         * slot 60 was still pending, so LSAX wrapped to a
         * small index.  Fold one sample into the base first;
         * without it the bound regresses by up to 64 slots
         * and refill stalls behind it.  A wrapped index is
         * always below the re-key threshold, so the re-key
         * branch below is unaffected. */
        fold = ra_sensor_wrap_fold(sensor_index, idx,
                                   RA_SENSOR_SLOTS);
        if (fold) sensor_base += fold;
        if ((unsigned)idx >= RA_SENSOR_REKEY_AT) {
            sensor_base += (unsigned)idx;
            sensor_index = 0;
            ra_spu_voice_setup(&spu, sensor_voice, sensor_addr,
                               sensor_pitch, 0, 0);
            ra_spu_key_on(&spu, 1u << sensor_voice);
            route_a_diag[509]++;
        } else {
            sensor_index = (unsigned)idx;
        }
    }
    sensor_completed = sensor_base + sensor_index;
    route_a_diag[507] = sensor_completed;
    route_a_diag[511] = sensor_index | (sensor_voice << 8) |
                        (1u << 16);
    if (irq_hits_track > sensor_last_change_hits + 16u) {
        sensor_dead = 1;
        route_a_diag[509] |= 1u << 16;
        route_a_diag[511] |= 1u << 17;
    }
}

static void service_refill_inner(int from_tick)
{
    if (resync_pending && from_tick == 1 && player.playing &&
        player.paused && voices_latched && ring_addr) {
        /* A re-sync resume whose ring write was refused:
         * retry it here, since the paused early return below
         * would otherwise leave the stream keyed off. */
        prefill_wait = 1;
        if (sra_resume(&player, generation) == SRA_OK) {
            resync_pending = 0;
            apply_volume();
        }
        prefill_wait = 0;
        return;
    }
    if (!player.playing || player.paused || !voices_latched || !ring_addr)
        return;
    /* TRIAL58: re-assert pitch, volume and the PMON/NON/EON
     * reserved bits on every service.  Native Flush rewrites
     * EON/NON from shadow and can write voice shadow fields;
     * only one Flush call site is wrapped by ra_flush_fix,
     * so an SE issued through another path could leave the
     * reserved pair pitch-modulated or re-pitched until the
     * next wrapped Flush.  Pitch/volume register writes
     * while playing are the native vibrato/volume mechanism
     * itself; ADSR is deliberately not rewritten (envelope
     * counter perturbation). */
    ra_spu_clear_masks(&spu, reserved_mask());
    ra_spu_voice_pitch(&spu, voices[0], player.track.pitch);
    ra_spu_voice_pitch(&spu, voices[1], player.track.pitch);
    if (sensor_active) {
        ra_spu_voice_pitch(&spu, sensor_voice, sensor_pitch);
        ra_spu_voice_volume(&spu, sensor_voice, 0, 0);
    }
    apply_volume();
    sensor_poll();
    {
        uint16_t vol_l = rd16(CONTROL + 0x144u);
        uint16_t vol_r = rd16(CONTROL + 0x146u);
        if (!fade_freeze_master &&
            vol_l <= 127u && vol_r <= 127u &&
            (vol_l != master_l || vol_r != master_r)) {
            master_l = vol_l;
            master_r = vol_r;
            route_a_diag[D_MASTER_VOL] = master_l | (master_r << 8);
            apply_volume();
        }
    }
    {
        uint32_t lsax = ra_spu_repeat_addr(&spu, voices[0]);
        unsigned nslots = RA_RING_BLOCKS / RA_SLOT_BLOCKS;
        unsigned est_slots;
        if (lsax != last_lsax) {
            last_lsax = lsax;
            route_a_diag[D_LSAX_CHANGES]++;
        }
        route_a_diag[D_LSAX_RAW] = lsax;
        est_slots = 0;
        /* Only the audio tick (from_tick == 1) feeds the tick
         * scheduler.  The CD-drive context passes 2, and the
         * old truthy test fed it too, inflating the estimate
         * roughly twofold (measured TRIAL66: schedticks 9132
         * against 4701 ticks of No.3 playback, schedslots 468
         * against ~268 real slots) -- which is what made the
         * TRIAL66b estimate-driven catch-up refill far ahead
         * of the loader frontier into an underrun storm. */
        if (from_tick == 1) {
            est_slots = ra_tick_sched_update(&tick_sched);
            route_a_diag[D_SCHED_TICKS] = tick_sched.ticks;
            route_a_diag[D_SCHED_SLOTS] = tick_sched.slots_done;
        }
        {
            int resync_now = 0;
            unsigned resync_adv = 0;
        if (irq_armed && ra_spu_irq_pending(&spu)) {
            /* Playhead entered irq_next_slot: the previous slot
             * is complete.  Acknowledge and re-arm at the
             * following boundary BEFORE refilling, so the
             * refill transfer (which also traps the IRQ) never
             * writes through the armed address.  The flag is
             * polled even in watchdog fallback: a late hit
             * proves the flag path alive and triggers the
             * re-sync below instead of leaving tick-driven
             * refill in charge for the rest of the track. */
            ra_spu_irq_ack(&spu);
            route_a_diag[D_IRQ_HITS]++;
            {
                uint32_t interval =
                    route_a_diag[D_TICKS] - last_irq_tick;
                int state_before = desync.state;
                enum ra_desync_action act =
                    ra_desync_on_hit(&desync, interval,
                                     irq_hits_track + 1u);
                if (state_before == RA_DESYNC_NORMAL &&
                    desync.state != RA_DESYNC_NORMAL)
                    route_a_diag[500]++;
                if (state_before == RA_DESYNC_CONFIRM &&
                    desync.state == RA_DESYNC_NORMAL &&
                    act == RA_DESYNC_NONE)
                    route_a_diag[501]++;
                route_a_diag[502] = desync.suspect_interval;
                route_a_diag[503] = desync.interval_x16 >> 4;
                if (act == RA_DESYNC_RESYNC && !irq_dead &&
                    !fade_out_pending) {
                    /* Lost boundaries confirmed by cadence:
                     * advance past the slots the long interval
                     * collapsed (suspect/estimate - 1 already
                     * counted), capped at 3. */
                    uint32_t est = desync.interval_x16 >> 4;
                    resync_now = 1;
                    resync_adv = est && desync.suspect_interval > est
                        ? desync.suspect_interval / est - 1u : 0;
                    if (resync_adv > 3u) resync_adv = 3u;
                }
            }
            irq_hits_track++;
            last_irq_tick = route_a_diag[D_TICKS];
            pending_refills++;
            irq_next_slot = (irq_next_slot + 1u) % nslots;
            irq_arm_next();
            if (irq_dead) {
                irq_dead = 0;
                irq_late = 1;
            }
        }
        if (from_tick == 1 && !irq_dead && !fade_out_pending &&
            !resync_now) {
            int state_before = desync.state;
            uint32_t gap = route_a_diag[D_TICKS] - last_irq_tick;
            enum ra_desync_action act =
                ra_desync_on_gap(&desync, gap, irq_hits_track);
            if (state_before == RA_DESYNC_NORMAL &&
                desync.state != RA_DESYNC_NORMAL)
                route_a_diag[500]++;
            if (act == RA_DESYNC_RESYNC) {
                resync_now = 1;
                resync_adv = ra_resync_advance_slots(
                    gap, desync.interval_x16, 3u);
            }
        }
        if (from_tick == 1 && !irq_dead && !fade_out_pending &&
            (irq_late || resync_now)) {
            /* Lost boundaries confirmed by cadence evidence
             * (or a late flag after watchdog fallback): the
             * count cannot be recovered from the 1-bit flag,
             * and refill would otherwise advance at most one
             * slot per ring lap for the rest of the track.
             * Re-key near the estimated playhead: advance
             * abs_played by the collapsed slots (capped at 3,
             * and by sra_advance_played at already-copied
             * source), refill the ring from there, key-on
             * re-arms the IRQ at slot 1.  irq_late resumes
             * keep abs_played as-is: tick-driven fallback may
             * already have inflated it past the playhead. */
            route_a_diag[493]++;
            route_a_diag[496] =
                route_a_diag[D_TICKS] - last_irq_tick;
            route_a_diag[498] = desync.interval_x16 >> 4;
            route_a_diag[499] = irq_hits_track;
            route_a_diag[497] = 0;
            if (!irq_late) {
                unsigned adv = resync_adv;
                if (adv > nslots - 1u) adv = nslots - 1u;
                while (adv > 0 &&
                       sra_advance_played(
                           &player, generation,
                           adv * RA_SLOT_BLOCKS) != SRA_OK)
                    adv--;
                route_a_diag[497] = adv;
            }
            irq_late = 0;
            prefill_wait = 1;
            if (sra_pause(&player, generation) == SRA_OK &&
                sra_resume(&player, generation) != SRA_OK)
                resync_pending = 1;
            prefill_wait = 0;
            apply_volume();
            route_a_diag[D_IRQ_PENDING] = pending_refills;
            route_a_diag[D_UNDERRUNS] = player.underruns;
            return;
        }
        }
        if (from_tick == 1 && !irq_dead && irq_hits_track == 0 &&
            tick_sched.slots_done > refilled_slots + pending_refills + 4u) {
            /* No flag yet although the estimate is a ring lap
             * ahead.  Before presuming the flag dead, re-assert
             * the arm: native SPU work (archive/VAB transfer,
             * card access) can clear the SPUCNT IRQ enable
             * after key-on, and re-arming the same boundary is
             * harmless while the playhead is still before it. */
            irq_arm_next();
        }
        if (from_tick == 1 && !irq_dead && irq_hits_track == 0 &&
            tick_sched.slots_done > refilled_slots + pending_refills + 32u) {
            /* Watchdog: the tick estimate is more than 32
             * slots ahead of IRQ-driven refills with no flag at
             * all, so the IRQ flag path is presumed dead
             * (enable semantics, native IRQ use, emulator
             * difference).  The threshold is deliberately far
             * beyond a ring lap: fast-forward loading runs
             * guest ticks far faster than audio time, so during
             * screen generation / card access the estimate can
             * lap the ring several times before the first real
             * boundary, and the old two-slot threshold would
             * hand refill to tick counting -- racing it ahead
             * of the playhead and the loader frontier -- for
             * the rest of the track.  Fall back to tick
             * counting (the TRIAL04 behaviour) rather than
             * repeating the ring, but keep the IRQ armed: a
             * late flag hit re-syncs via irq_late above. */
            irq_dead = 1;
            route_a_diag[D_IRQ_FALLBACKS]++;
            pending_refills += tick_sched.slots_done -
                               (refilled_slots + pending_refills);
        } else if (irq_dead && from_tick == 1) {
            pending_refills += est_slots;
        }
        if (pending_refills >= nslots) {
            route_a_diag[D_FAULTS]++;
            pending_refills = nslots - 1u;
        }
        while (pending_refills > 0) {
            int rc;
            /* Sensor bound (see ra_sensor_slot_index): refill
             * never passes the slots the sensor voice has
             * completed, so an extra IRQ hit -- whatever
             * voice read through the armed address, whatever
             * the tick rate -- cannot make refill overwrite
             * the playing slot.  diag[508] counts deferrals.
             * Applies in watchdog fallback too: tick-driven
             * pending is exactly what raced ahead there. */
            if (sensor_active && !sensor_dead &&
                refilled_slots >= sensor_completed) {
                route_a_diag[508]++;
                break;
            }
            /* Refill-ahead guard (see ra_refill_allowed_slots),
             * fallback when the sensor is unavailable/dead:
             * extra IRQ hits must not let refill lap the
             * playhead and overwrite the playing slot with
             * source one ring lap ahead (F No.3 doubling).
             * diag[506] counts deferrals.  The watchdog
             * fallback is exempt: its pending count already
             * comes from the tick estimate itself. */
            if ((!sensor_active || sensor_dead) && !irq_dead &&
                refilled_slots >= ra_refill_allowed_slots(
                                      tick_sched.ticks,
                                      /* Cap the interval at nominal:
                                       * a long measured interval can
                                       * also mean hits were missed,
                                       * and using it verbatim would
                                       * block legit refill until
                                       * pending laps the ring.  A
                                       * genuinely fast tick then
                                       * gets a looser guard, never a
                                       * tighter one.  (The estimate
                                       * is still contaminated by
                                       * extra hits shortening it --
                                       * 16 vs 19.5 nominal measured
                                       * in F options -- which is why
                                       * this is only the fallback.) */
                                      desync.interval_x16 >
                                              (player.track.pitch
                                                   ? (312u * 4096u) /
                                                         player.track.pitch
                                                   : 312u)
                                          ? (player.track.pitch
                                                 ? (312u * 4096u) /
                                                       player.track.pitch
                                                 : 312u)
                                          : desync.interval_x16)) {
                route_a_diag[506]++;
                break;
            }
            rc = sra_on_slot_done(&player, generation);
            if (rc == SRA_DEFERRED) break; /* retry next tick */
            if (rc != SRA_OK) { pending_refills = 0; break; }
            pending_refills--;
            refilled_slots++;
            if (from_tick == 0) route_a_diag[240]++;
            else if (from_tick == 2) route_a_diag[233]++;
        }
        route_a_diag[D_IRQ_PENDING] = pending_refills;
        route_a_diag[D_UNDERRUNS] = player.underruns;
    }
}
