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
 * effective source is the global setting only.  In the sound
 * select, SELECT flips that same global setting (config bit4
 * plus the cmd12 manager update, exactly like the options
 * item) and re-requests the currently playing track from the
 * start in the new source (cmd5 fade-out -> cmd0/1/2/3, the
 * native selection sequence); the options value drawn behind
 * the sound-select overlay shows the new mode.  When nothing
 * is playing the flip applies from the next Play.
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
extern int ra_native_directory(int, int);
extern void ra_native_enqueue(int);

#define SEQ_BASE 0x801a0000u
#define SEQ_CTX_TABLE 0x8015b0f8u
#define CONTROL 0x80154828u
#define VOICE_RECORDS 0x801500b8u
#define VOICE_COUNT 0x801545e8u
#define RESERVED_MASK 0x8012f9fcu
#define KON_SHADOW 0x8014f500u
#define KOF_SHADOW 0x8015bc08u
#define EON_SHADOW 0x8014f54au
#define NON_SHADOW 0x8014fe7cu
#define CARD_STATE 0x80147834u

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
volatile uint32_t route_a_diag[256];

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
#define CONFIG_FLAGS 0x8019ba68u
static int config_seen;
/* Manager mono byte (cmd12 state, display index in the in-game
 * config) and the SEQ driver mono flag it drives through the
 * setters at 0x8010650c/0x8010651c.  The boot patch makes the
 * mono setter write 0, so the driver flag must stay 0 (stereo)
 * in both SS and PS selections; diag[217] packs the current
 * pair and diag[218] latches any tick/play sample with the
 * driver flag set after the config struct exists. */
#define MANAGER_MONO_BYTE 0x80154961u
#define DRIVER_MONO_FLAG 0x8015190cu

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
    ra_toggle_set(&source_toggle, ra_ss_from_config_flags(flags));
    route_a_ss_enabled = source_toggle.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
}

/* Sound-select SELECT toggle.  Screen state comes from the
 * generation-entry hooks (sound select 0x800ba704 sets,
 * options 0x800b970c clears; both run once per screen entry,
 * the sound select resets its transport cursor there).
 * Pad pressed-edge word 0x80153b5a, SELECT = 0x0100 (held
 * word +2, measured in the sound select with SELECT held:
 * held/prev 0x0100, edge 0).  SELECT has no native use in
 * this screen (held SELECT changed nothing on screen).
 * diag[219] = st_active | sound-select entries<<8 |
 * options entries<<16, diag[220] = flips, diag[221] =
 * restarts | last bgm<<8 | queue-short skips<<16,
 * diag[222] = last pressed word seen while active. */
#define PAD_PRESSED 0x80153b5au
#define PAD_SELECT 0x0100u
#define PAD_CIRCLE 0x0020u
#define PAD_CROSS 0x0040u
static int st_active;
static int st_inject_stage;
static int st_inject_count;
static int st_inject_tries;
static int st_enter_count;
static int st_enter_at_flip;

void ra_sound_select_enter_impl(void)
{
    st_active = 1;
    st_enter_count++;
    route_a_diag[219] = 1u |
        (((route_a_diag[219] >> 8) + 1u & 0xffu) << 8) |
        (route_a_diag[219] & 0xff0000u);
}

void ra_options_enter_impl(void)
{
    st_active = 0;
    route_a_diag[219] = (route_a_diag[219] & 0xff00u) |
        (((route_a_diag[219] >> 16) + 1u & 0xffu) << 16);
}

/* Flip the global source exactly like the options item
 * (script handler 0x800b8cd0: enqueue cmd12 with the mono
 * argument for SS / stereo for PS, then flip config bit4),
 * then, if a track is playing, re-request it from the start
 * with the native selection sequence (cmd5 fade-out, cmd0
 * bgm, cmd1, cmd2, cmd3 volume -- the words the sound-test
 * play handler at 0x800e7c64 enqueues).  Runs in main
 * context at the CD driver entry, like every other manager
 * queue user. */
static void st_select_flip(void)
{
    uint32_t flags = rd32(CONFIG_FLAGS);
    unsigned queued = rd8(CONTROL + 0x149u);
    int playing = rd8(CONTROL + 0x14bu) == 0x81u;
    unsigned bgm = rd8(CONTROL + 0x148u);
    if (playing && 63u - queued < 6u) {
        route_a_diag[221] += 0x10000u; /* no room: flip only */
        playing = 0;
    }
    /* No cmd12: its only effects are the manager mono byte
     * and the patched-out mono setter, and queueing it ahead
     * of the restart sequence left the SS->PS switch with
     * dead menu input (TRIAL34/35/37).  Config bit4 alone
     * drives the display index and sync_source_toggle. */
    *(volatile uint32_t *)CONFIG_FLAGS = flags ^ 0x10u;
    config_seen = 1;
    sync_source_toggle();
    route_a_diag[220]++;
    /* The options value behind the overlay is drawn once at
     * generation time (TRIAL26: flip+restart worked, display
     * stayed PS; TRIAL27: calling the generation functions
     * directly erased all text, since text rendering is done
     * by the script VM after generation; TRIAL28/29: direct
     * glyph draw into the text image did not reach the
     * screen).  Re-enter the sound select through the native
     * input path instead: inject cross (exit to options,
     * which redraws the value) then circle (re-enter, cursor
     * stays on the sound-select item).  The restart sequence
     * below is already queued, so playback is unaffected
     * apart from the screen flicker. */
    st_inject_stage = 3;
    st_inject_count = 0;
    st_inject_tries = 0;
    st_enter_at_flip = st_enter_count;
    st_active = 0;
    if (!playing) return;
    ra_native_enqueue(0x0501007f);
    ra_native_enqueue((int)(bgm << 16));
    ra_native_enqueue(0x01000000);
    ra_native_enqueue(0x02000000);
    ra_native_enqueue(0x03005858);
    route_a_diag[221] = (route_a_diag[221] & 0xff0000u) |
                        (bgm << 8) |
                        ((route_a_diag[221] + 1u) & 0xffu);
}

static void st_poll_select(void)
{
    uint16_t pressed;
    if (st_inject_stage) return;
    if (!st_active) return;
    pressed = rd16(PAD_PRESSED);
    if (pressed) route_a_diag[222] = pressed;
    if (pressed & PAD_SELECT) st_select_flip();
}

/* Called from the pad input update wrapper after the native
 * update, once per frame.  Stage 1 injects cross once to
 * exit to options (which redraws the value), waits 90
 * frames, stage 2 injects circle every 30 frames until the
 * sound-select generation hook reports re-entry.  A single
 * circle 15 or 60 frames after cross was ignored
 * (TRIAL32/33); repeating until re-entry worked for
 * PS->SS, but SS->PS exit did not call the options
 * generation hook, so completion is judged by the
 * sound-select entry count, not st_active (TRIAL34). */
void ra_input_inject_impl(void)
{
    volatile uint16_t *pad;
    uint16_t bit;
    if (!st_inject_stage) return;
    if (st_enter_count != st_enter_at_flip) {
        st_inject_stage = 0;
        return;
    }
    if (st_inject_stage == 3) {
        /* Wait 360 frames for the restarted track load to
         * settle: injecting cross during the SS->PS native
         * load removed the overlay without regenerating
         * options, leaving the old value on screen and
         * circle unaccepted (TRIAL35).  A queue-empty
         * condition never held during SS streaming
         * (TRIAL36), so this is a fixed delay. */
        if (++st_inject_count >= 360) {
            st_inject_stage = 1;
            st_inject_count = 2;
            st_inject_tries = 0;
        }
        return;
    }
    if (--st_inject_count > 0) return;
    if (st_inject_stage == 1 && st_inject_tries >= 1) {
        st_inject_stage = 2;
        st_inject_tries = 0;
        st_inject_count = 30;
        return;
    }
    if (++st_inject_tries > 40) {
        st_inject_stage = 0;
        route_a_diag[224] |= 0x100u;
        return;
    }
    pad = (volatile uint16_t *)(PAD_PRESSED - 2u);
    bit = (uint16_t)(st_inject_stage == 1 ?
                     PAD_CROSS : PAD_CIRCLE);
    /* pressed +2, held +4, repeat +6, and the mirrored
     * second pad at +18/+20/+22 (TRIAL31 pressed-only
     * injection was not seen by the menu VM). */
    pad[1] |= bit; pad[2] |= bit; pad[3] |= bit;
    pad[9] |= bit; pad[10] |= bit; pad[11] |= bit;
    route_a_diag[223]++;
    route_a_diag[224] = st_inject_tries |
                        ((uint32_t)st_inject_stage << 8);
    st_inject_count = st_inject_stage == 1 ? 90 : 30;
}

static struct sra_player player;
static struct ra_spu spu;
static uint32_t generation;
static int initialized;
static int active_owner;
static int active_track;
static int user_paused;
static int io_depth;
static int card_held;
static unsigned voices[2];
static int voices_latched;
static uint32_t ring_addr; /* 0 = not allocated */
static uint16_t master_l, master_r; /* 0..127 */
static uint16_t player_vol;         /* 0..0x3fff from the model */
static int prefill_wait;
/* Stream fade gain 0..256 following cmd5/cmd6 (see cue.h). */
static unsigned fade_gain = 256;
static unsigned fade_target = 256;
static unsigned fade_from = 256;
static unsigned fade_frames;
static unsigned fade_elapsed;
static int fade_sweep; /* hardware volume sweep owns the pair */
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
    uint32_t b = (rd32(0x8014fec8u) & 0xffu) |
                 ((rd32(0x8014fec8u + 4u) & 0xffu) << 8) |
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
        voices_latched = 1;
        route_a_diag[D_VOICES] = voices[0] | (voices[1] << 8);
    }
    *(volatile uint32_t *)RESERVED_MASK |= voice_mask();
    for (i = 0; i < 2; i++) {
        uint8_t *rec = (uint8_t *)(VOICE_RECORDS + voices[i] * 54u);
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
             (uint16_t)(rd16(shadows[i]) & ~(uint16_t)voice_mask()));
        *(volatile uint8_t *)(shadows[i] + 2u) &=
            (uint8_t)~(voice_mask() >> 16);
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
    if (voices_latched) ra_spu_clear_masks(&spu, voice_mask());
    route_a_diag[D_FLUSH_FIXES]++;
}

static uint16_t scaled(uint16_t vol, uint16_t master)
{
    return (uint16_t)(((uint32_t)vol * master) / 127u);
}

static uint16_t faded(uint16_t vol, uint16_t master)
{
    return (uint16_t)(((uint32_t)scaled(vol, master) * fade_gain) / 256u);
}

static void apply_volume(void)
{
    /* diag[212..215]: last written left volume, master/gain
     * packed, latched/playing, apply count. */
    route_a_diag[212] = faded(player_vol, master_l);
    route_a_diag[213] = master_l | (master_r << 8) | (fade_gain << 16);
    route_a_diag[214] = (voices_latched ? 1u : 0u) |
                        (player.playing ? 2u : 0u) |
                        ((uint32_t)voices[0] << 8) |
                        ((uint32_t)voices[1] << 16);
    route_a_diag[215]++;
    if (!voices_latched) return;
    /* While the hardware sweep runs, manual writes would cancel
     * it.  The tick ramp reaching gain 0 must not pin silence
     * either: on a track change the ticks burst after archive
     * CD steps, so the manual zero cut the sweep early in audio
     * time and the old track stopped at full level (TRIAL24
     * user report).  The sweep owns the pair until stop/start
     * (io_key_off zeroes, fade_reset/start clear the flag);
     * for the stop button it simply reaches and holds zero. */
    if (fade_sweep) return;
    ra_spu_voice_volume(&spu, voices[0], faded(player_vol, master_l), 0);
    ra_spu_voice_volume(&spu, voices[1], 0, faded(player_vol, master_r));
}

static void fade_reset(void)
{
    fade_gain = fade_target = fade_from = 256;
    fade_frames = fade_elapsed = 0;
    fade_sweep = 0;
    route_a_diag[190] = fade_gain;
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
    ra_spu_clear_masks(&spu, voice_mask());
    ra_spu_voice_setup(&spu, voices[0], ring_addr, pitch,
                       faded(player_vol, master_l), 0);
    ra_spu_voice_setup(&spu, voices[1],
                       ring_addr + RA_RING_BLOCKS * 16u, pitch, 0,
                       faded(player_vol, master_r));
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
    route_a_diag[D_IRQ_PENDING] = 0;
    irq_arm_next();
    ra_spu_key_on(&spu, voice_mask());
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
    ra_spu_key_off(&spu, voice_mask());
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
    /* diag[208..211]: last stop tick, gain, fade elapsed,
     * fade frames -- whether a switch cut the stream before
     * the fade ramp finished. */
    route_a_diag[208] = route_a_diag[D_TICKS];
    route_a_diag[209] = fade_gain;
    route_a_diag[210] = fade_elapsed;
    route_a_diag[211] = fade_frames;
    if (player.playing) {
        sra_stop(&player, generation);
        route_a_diag[D_STOPS]++;
    }
    active_owner = -1;
    active_track = -1;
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
    if (!ring_addr) return;
    ra_native_spu_free((int)ring_addr);
    ring_addr = 0;
    route_a_diag[D_RING_ADDR] = 0;
    route_a_diag[94]++;
}

static void apply_pause(void)
{
    int desired = user_paused || io_depth > 0 || card_held;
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
    track.left = (const uint8_t *)RA_CACHE_BASE;
    track.right = 0;
    track.intro_blocks = cfg->intro_blocks;
    track.total_blocks = cfg->total_blocks;
    track.pitch = cfg->pitch;
    assert_reservation();
    if (!voices_latched || ensure_ring() != 0) return -1;
    read_master_volume();
    if (player.playing) stop_stream();
    fade_reset();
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
    route_a_diag[D_TARGET_PLAYS]++;
    route_a_diag[D_ACTIVE_TRACK] = (uint32_t)idx;
    route_a_diag[D_ACTIVE_OWNER] = (uint32_t)owner;
    route_a_diag[D_GENERATION] = generation;
    apply_pause();
    return 0;
}

static void cancel_pending(void)
{
    pending_track = -1;
    pending_owner = -1;
    pending_started = 0;
    loader_wanted = 0;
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
    if (player.playing) stop_stream();
    cancel_pending();
    pending_track = idx;
    pending_owner = owner;
    pending_mode = mode;
    pending_loops = loops;
    pending_started = 0;
    pending_retries = 0;
    user_paused = 0;
    loader_wanted = 1;
    route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)idx;
}

static void drive_loader(void)
{
    unsigned ev;
    if (io_depth > 0 || card_held) return; /* movie/card own CD */
    if (loader_wanted &&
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
        if (ra_cd_begin(&cd_loader, cfg->container_offset_sectors,
                        cfg->file_sectors,
                        cfg->total_blocks, RA_SLOT_BLOCKS,
                        RA_HEAD_SLOTS, RA_CHUNK_SLOTS,
                        (uint8_t *)RA_CACHE_BASE) != 0) {
            route_a_diag[D_CD_ERRORS]++;
            stream_fallback();
            return;
        }
        loader_wanted = 0;
        pending_tick = route_a_diag[D_TICKS];
    }
    ev = ra_cd_tick(&cd_loader, ra_cd_hw_io());
    route_a_diag[D_CD_STATE] = (uint32_t)cd_loader.state;
    route_a_diag[D_CD_SLOTS_LOADED] = cd_loader.slots_loaded;
    route_a_diag[D_CD_CHUNKS] = cd_loader.chunks_issued;
    route_a_diag[D_CD_YIELDS] = cd_loader.yields;
    route_a_diag[D_CD_QUEUE] = ra_cd_hw_queue_state();
    route_a_diag[D_CD_MODE] = rd32(0x8014fec8u + 0xcu);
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
            ra_fnv1a((const uint8_t *)RA_CACHE_BASE, 256u);
        if (pending_track >= 0 && !pending_started) {
            if (start_cached(pending_track, pending_owner,
                             ra_cd_loaded_blocks(&cd_loader)) == 0) {
                pending_started = 1;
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
void ra_cd_drive_impl(void)
{
    int cookie;
    if (!initialized || busy) return;
    cookie = ra_native_enter();
    route_a_diag[D_DRIVE_COOKIE] = (uint32_t)cookie;
    busy = 1;
    route_a_diag[D_CD_DRIVES]++;
    if (!route_a_diag[D_TEXT_CHANGE_DRIVE_AT] &&
        rd32((uint32_t)sra_start + 12u) != 0x27bdffb8u)
        route_a_diag[D_TEXT_CHANGE_DRIVE_AT] =
            route_a_diag[D_CD_DRIVES];
    trace_sample();
    st_poll_select();
    cd_loader.hold_issue = cd_loader.in_flight;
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
    if (!initialized || !ra_cd_hw_our_slot_active()) return;
    route_a_diag[D_SYNC_WAITS]++;
    for (spin = 0; spin < 4000000u; spin++) {
        if (!ra_cd_hw_our_slot_active()) return;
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
                (volatile uint32_t *)(0x801296bcu + id * 4u);
            volatile uint32_t *ram_slot =
                (volatile uint32_t *)(0x8012963cu + id * 4u);
            if (*ram_slot == 0xffffffffu && *name_slot &&
                *(const uint8_t *)*name_slot == 0) {
                *name_slot = (uint32_t)ra_container_name;
                route_a_diag[D_NAME_INJECT] = 1u | (id << 8);
            }
        }
    }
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
         * lands here, at the next track start, not at flip time. */
        if (player.playing) stop_stream();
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
        if (vol_l <= 127u) master_l = vol_l;
        if (vol_r <= 127u) master_r = vol_r;
        route_a_diag[D_MASTER_VOL] = master_l | (master_r << 8);
        if (player.playing) stop_stream();
        fade_reset();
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
    } else if (owner == pending_owner) {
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
    } else if (owner == pending_owner) {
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
 * volume, frames): the +0xa counter is frames.  The stream gain
 * ramps in the audio tick over the same frame count.  Native
 * call always runs with the original args.  diag[188]=fade-out
 * calls, [189]=fade-in calls, [190]=current gain,
 * [191]=last frame count. */
void ra_fade_out_impl(int owner, int vol, int frames)
{
    /* diag[192..207]: last four fade-out calls, 4 words each:
     * tick, owner+1 | playing<<8 | (active_owner+1)<<16 |
     * gain<<24 (gain capped at 255), vol, frames.  Switch-time
     * fade absence (TRIAL15) needs the accepted/rejected and
     * frame-count evidence per call, not just the last call. */
    unsigned slot = 192u + (route_a_diag[188] & 3u) * 4u;
    route_a_diag[slot] = route_a_diag[D_TICKS];
    route_a_diag[slot + 1u] =
        (uint32_t)(owner + 1) | (player.playing ? 0x100u : 0u) |
        ((uint32_t)(active_owner + 1) << 16) |
        ((fade_gain > 255u ? 255u : fade_gain) << 24);
    route_a_diag[slot + 2u] = (uint32_t)vol;
    route_a_diag[slot + 3u] = (uint32_t)frames;
    route_a_diag[188]++;
    route_a_diag[191] = (uint32_t)frames;
    if (player.playing && owner == active_owner && frames > 0) {
        fade_from = fade_gain;
        fade_target = 0;
        fade_frames = (unsigned)frames;
        fade_elapsed = 0;
        /* Hardware volume sweep, linear decrease.  The tick
         * ramp alone is guest-CPU-time, not audio-time: a track
         * change blocks the guest in archive CD steps, ticks
         * defer and then burst, so the gain fell in milliseconds
         * of audio time and the old track cut abruptly
         * (TRIAL15 user report; TRIAL16DIAG/17/18DIAG captures:
         * fade accepted, 127 frames, gain 0 before stop, RMS
         * full level then -70dB in one 0.25s window).  The stop
         * button has no archive load, so its tick ramp spread
         * over audio time and faded audibly.
         *
         * PS fade derived from disassembly: cmd5 sets
         * delta=-vol (max -127), frames=vol*1 (max 127) in the
         * channel context (+0x48/+0x9c); the tick update at
         * 0x800ffa0c increments elapsed (+0xa0) each 60Hz tick
         * and sets channel volume offset = delta*elapsed/frames
         * clamped 0..127 -- linear amplitude 127->0 over
         * 127 ticks, about 2.12s.
         *
         * Sweep match, calibrated by capture: shift 15 step 2
         * reached -20dB in about 1.0s of audio (TRIAL25 first
         * build), roughly half the PS curve (-6dB at 1.06s,
         * -20dB at 1.91s for linear amplitude over 2.12s), so
         * shift 16 step 2 (half rate) is the match.  The
         * previous shift 15 step 0 was faster still and the
         * user heard the stop fade worsen and no switch fade
         * (TRIAL24).  Duration scales with the starting level,
         * as the PS frame count scales with vol.  Shift scales
         * with the frame count. */
        if (voices_latched) {
            unsigned shift = 16;
            int f = frames;
            while (f >= 254 && shift < 20) { f >>= 1; shift++; }
            while (f < 127 && shift > 12) { f <<= 1; shift--; }
            fade_sweep = 1;
            ra_spu_voice_volume(&spu, voices[0],
                                (uint16_t)(0xa000u | (shift << 2) | 2u), 0);
            ra_spu_voice_volume(&spu, voices[1], 0,
                                (uint16_t)(0xa000u | (shift << 2) | 2u));
            route_a_diag[216] = shift;
        }
    }
    ra_native_crescendo(owner, vol, frames);
}

void ra_fade_in_impl(int owner, int vol, int frames)
{
    route_a_diag[189]++;
    route_a_diag[191] = (uint32_t)frames;
    if (player.playing && owner == active_owner && frames > 0) {
        fade_from = fade_gain;
        fade_target = 256;
        fade_frames = (unsigned)frames;
        fade_elapsed = 0;
        fade_sweep = 0;
    }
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
    cancel_pending();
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
    io_begin();
    rc = ra_native_movie(id, skippable);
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
    assert_reservation();
    if (busy) return;
    card = rd32(CARD_STATE);
    {
        int held = (card == 1u || card == 3u);
        if (held != card_held) {
            card_held = held;
            if (held) route_a_diag[D_CARD_PAUSES]++;
            apply_pause();
        }
    }
    if (fade_gain != fade_target) {
        fade_elapsed++;
        fade_gain = ra_fade_gain_at(fade_from, fade_target,
                                    fade_frames, fade_elapsed);
        route_a_diag[190] = fade_gain;
        apply_volume();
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
                        route_a_diag[D_WATCH_CLEARS]++;
                        if (expired)
                            route_a_diag[D_WATCH_TIMEOUTS]++;
                    }
                }
            } else if (expired) {
                watch_active = 0;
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
    if (!player.playing || player.paused || !voices_latched || !ring_addr)
        return;
    {
        uint16_t vol_l = rd16(CONTROL + 0x144u);
        uint16_t vol_r = rd16(CONTROL + 0x146u);
        if (vol_l <= 127u && vol_r <= 127u &&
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
        est_slots = ra_tick_sched_update(&tick_sched);
        route_a_diag[D_SCHED_TICKS] = tick_sched.ticks;
        route_a_diag[D_SCHED_SLOTS] = tick_sched.slots_done;
        if (!irq_dead && irq_armed && ra_spu_irq_pending(&spu)) {
            /* Playhead entered irq_next_slot: the previous slot
             * is complete.  Acknowledge and re-arm at the
             * following boundary BEFORE refilling, so the
             * refill transfer (which also traps the IRQ) never
             * writes through the armed address. */
            ra_spu_irq_ack(&spu);
            route_a_diag[D_IRQ_HITS]++;
            irq_hits_track++;
            pending_refills++;
            irq_next_slot = (irq_next_slot + 1u) % nslots;
            irq_arm_next();
        }
        if (!irq_dead && irq_hits_track == 0 &&
            tick_sched.slots_done > refilled_slots + pending_refills + 2u) {
            /* Watchdog: the tick estimate is more than two slots
             * ahead of IRQ-driven refills, so the IRQ flag path
             * is presumed dead (enable semantics, native IRQ
             * use, emulator difference).  Fall back to tick
             * counting for the rest of the track -- the TRIAL04
             * behaviour, which played the first loop correctly
             * -- rather than repeating the ring. */
            irq_dead = 1;
            route_a_diag[D_IRQ_FALLBACKS]++;
            irq_disarm();
            pending_refills += tick_sched.slots_done -
                               (refilled_slots + pending_refills);
        } else if (irq_dead) {
            pending_refills += est_slots;
        }
        if (pending_refills >= nslots) {
            route_a_diag[D_FAULTS]++;
            pending_refills = nslots - 1u;
        }
        while (pending_refills > 0) {
            int rc = sra_on_slot_done(&player, generation);
            if (rc == SRA_DEFERRED) break; /* retry next tick */
            if (rc != SRA_OK) { pending_refills = 0; break; }
            pending_refills--;
            refilled_slots++;
        }
        route_a_diag[D_IRQ_PENDING] = pending_refills;
        route_a_diag[D_UNDERRUNS] = player.underruns;
    }
}
