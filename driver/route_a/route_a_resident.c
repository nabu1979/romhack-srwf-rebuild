/* Route A PoC-A resident adapter (F Final / SLPS_019.24).
 *
 * Replaces the score resident for this PoC: target tracks (config
 * table, identified by SEQ size+FNV-1a at the native SEQ buffer)
 * stream from a .ras payload held in expanded RAM through two
 * reserved SPU voices and a 64KiB SPU-RAM ring; every other cue is
 * passed through to the native API unchanged.  Native archive, index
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
 * Source toggle (section 9): route_a_ss_enabled is the global
 * original/SS switch, default SS (RA_SS_DEFAULT, build option
 * --native-default flips it).  It is consulted only at Play: OFF
 * passes even matched target cues to native Play.  Flipping it
 * while a stream plays does not stop or restart that track; the
 * next Play decides.  No UI writes it yet; ra_set_ss_enabled() is
 * the entry point a future UI hook will call, and direct pokes of
 * the variable (emulator) are picked up at the next Play/tick.
 *
 * Sound-test override (section 9): route_a_st_override_active /
 * route_a_st_ss_enabled are a separate audition-only switch.  A
 * future sound-test entry hook calls ra_st_enter() (inherits the
 * global value), the in-screen UI calls ra_set_st_ss_enabled(),
 * and the exit hook calls ra_st_exit() (discards the choice).
 * While active it wins over the global at Play; the global is
 * never modified from inside the sound test.  Entry/exit/input/
 * draw hooks are not identified yet, so nothing calls these in
 * game; emulator pokes (set ss var, then active=1) are adopted
 * at the next Play/tick for PoC-A A/B checks.
 */
#include <stdint.h>
#include "srwf_route_a.h"
#include "route_a_spu.h"
#include "route_a_cue.h"
#include "route_a_cd.h"
#include "route_a_cd_hw.h"
#include "route_a_config.h"

#ifndef RA_SS_DEFAULT
#define RA_SS_DEFAULT 1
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
extern int ra_native_cmd0(void);
extern int ra_native_cmd1(void);
extern int ra_native_cmd2(void);
extern int ra_native_archive_load(int, int, int);
extern void ra_native_se_stop_all(void);
extern void ra_native_se_stop(int);
extern void ra_native_vab_close(int);
extern void ra_native_cd_driver(void);
extern void ra_native_volume(int, int, int);
extern void ra_native_all_key_off(int);
extern int ra_native_spu_malloc(int);
extern int ra_native_movie(int, int);
extern int ra_native_save(void);
extern int ra_native_directory(int, int);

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
    D_ST_OVERRIDE, D_EFFECTIVE_SS,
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
     * per-track begin counts packed 8 bits each, and the native
     * CD mode word (header +0xc) sampled each loader tick. */
    D_CD_FILE_ID, D_CD_HEADER0, D_CD_START_FAILS, D_CD_HEAD_FNV,
    D_CD_BEGINS, D_CD_MODE,
    /* TRIAL04: tick-side SEQ-change switch detection. */
    D_SEQ_SWITCHES, D_SEQ_TRACK,
    /* TRIAL05: switch-path discrimination.  Pause/resume hook
     * call counts, switches taken at resume, completed
     * incremental SEQ scans, last Play cue index. */
    D_PAUSE_CALLS, D_RESUME_CALLS, D_RESUME_SWITCHES,
    D_SEQ_SCANS, D_PLAY_IDX,
    /* TRIAL06: early prefetch / fade / main-context loader. */
    D_EARLY_PREFETCH, D_ADOPTIONS, D_FADE_OUTS, D_FADE_INS,
    D_CD_DRIVES, D_MANAGER,
    /* TRIAL07: manager-sequence short-circuit + sync hold. */
    D_SC_BEGINS, D_SC_STARTS, D_SC_WAITS, D_SC_ESCAPES,
    D_SC_TRACK, D_SYNC_STEPS,
    /* TRIAL08: cmd1 wait bound / stuck-slot recovery / sync
     * veneer reentrancy guard (section 24). */
    D_SC_WAIT_MAX, D_CD_RECOVERIES, D_SYNC_NESTED
};
volatile uint32_t route_a_diag[96];

/* Global original/SS toggle: 1 = SS stream for target cues,
 * 0 = everything native.  Non-static so a future UI hook (and an
 * emulator memory poke) can reach it by symbol. */
volatile uint32_t route_a_ss_enabled;
static struct ra_source_toggle source_toggle;

/* Sound-test audition override, separate from the global above. */
volatile uint32_t route_a_st_override_active;
volatile uint32_t route_a_st_ss_enabled;
static struct ra_source_override st_override;

static void sync_toggle_diag(void)
{
    route_a_diag[D_SS_ENABLED] = route_a_ss_enabled ? 1u : 0u;
    route_a_diag[D_TOGGLE_SWITCHES] = source_toggle.switches;
    /* packed: bit1 = override active, bit0 = override SS value;
     * enters count in the high half. */
    route_a_diag[D_ST_OVERRIDE] =
        (st_override.active ? 2u : 0u) |
        (st_override.ss_enabled ? 1u : 0u) |
        ((uint32_t)st_override.enters << 16);
    route_a_diag[D_EFFECTIVE_SS] = (uint32_t)ra_route_ss_effective(
        &source_toggle, &st_override, 1);
}

/* Adopt direct pokes of the toggle/override variables (emulator)
 * as state.  Poke protocol for the override: set
 * route_a_st_ss_enabled first, then route_a_st_override_active=1. */
static void adopt_toggle_pokes(void)
{
    if ((route_a_ss_enabled ? 1 : 0) != source_toggle.ss_enabled)
        ra_toggle_set(&source_toggle, route_a_ss_enabled ? 1 : 0);
    if ((route_a_st_ss_enabled ? 1 : 0) != st_override.ss_enabled &&
        st_override.active)
        ra_override_set(&st_override, route_a_st_ss_enabled ? 1 : 0);
    if ((route_a_st_override_active ? 1 : 0) != st_override.active) {
        if (route_a_st_override_active) {
            ra_override_enter(&st_override, source_toggle.ss_enabled);
            ra_override_set(&st_override,
                            route_a_st_ss_enabled ? 1 : 0);
        } else {
            ra_override_exit(&st_override);
        }
    }
    sync_toggle_diag();
}

/* Entry point for a future options-screen UI hook.  Deliberately
 * does not stop or restart a playing stream; the next Play
 * applies the new value. */
void ra_set_ss_enabled(int ss_enabled)
{
    ra_toggle_set(&source_toggle, ss_enabled);
    route_a_ss_enabled = source_toggle.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
}

/* Entry points for future sound-test hooks (not yet identified).
 * Enter inherits the global value; exit discards the audition
 * choice; in-screen flips never touch the global. */
void ra_st_enter(void)
{
    ra_override_enter(&st_override, source_toggle.ss_enabled);
    route_a_st_override_active = 1;
    route_a_st_ss_enabled = st_override.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
}

void ra_st_exit(void)
{
    ra_override_exit(&st_override);
    route_a_st_override_active = 0;
    route_a_st_ss_enabled = 0;
    sync_toggle_diag();
}

void ra_set_st_ss_enabled(int ss_enabled)
{
    if (ra_override_set(&st_override, ss_enabled))
        route_a_st_ss_enabled = st_override.ss_enabled ? 1u : 0u;
    sync_toggle_diag();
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
/* TRIAL06 early prefetch: pending_adopted is 0 while the head
 * is being prefetched during the native fade/load sequence
 * (before Play); Play adopts it and only then may playback
 * start.  pending_head_ready records head arrival before
 * adoption.  The tick-side SEQ scan (TRIAL04/05) is gone: the
 * native switch sequence (section 21) always delivers Play
 * with the new SEQ in the buffer, so polling the buffer only
 * raced the manager's own stop/close/Play commands. */
static int pending_adopted;
static int pending_head_ready;
/* Stream fade gain 0..256, ramped in the audio tick toward
 * fade_target at fade_step per tick.  The native crescendo /
 * decrescendo calls only move the native SEQ volume; without
 * this the stream played at full volume through the native
 * fade-out and was cut by the stop hook. */
static unsigned fade_gain = 256;
static unsigned fade_target = 256;
static unsigned fade_step;
/* TRIAL07 manager-sequence short-circuit (section 23): when
 * cmd0 names a kind-1 target and the effective source is SS,
 * the native archive/SEQ/VAB load is skipped entirely and the
 * RAS2 head load runs instead.  sc_track is the cfg index
 * latched at cmd0 (-1 = native sequence); it stays latched
 * until cmd2 starts the stream or an escape converts back to
 * the native sequence, so flipping the global toggle or the
 * sound-test override mid-sequence cannot half-apply: the
 * flip lands at the next cue request, as at Play.  The stream
 * owner in this mode is the manager's own -1 (no native SEQ
 * owner exists); every native passthrough below guards
 * owner < 0 so the sentinel never reaches the native library,
 * whose context table would be indexed at -1. */
static int sc_track = -1;
static unsigned sc_bgm;
/* TRIAL08 (section 24): frames cmd1/cmd2 have spent waiting
 * in the current short-circuit sequence.  Bounded by
 * RA_SC_WAIT_LIMIT so a starved head load converts back to
 * the native sequence instead of blocking the manager queue
 * (and title progress behind it) indefinitely. */
static unsigned sc_wait_frames;
/* Sync-read hold (section 23): while set, drive_loader polls
 * but issues nothing, so the sync veneer can drive the native
 * CD driver to idle and let the native synchronous read queue
 * ahead of the next stream chunk. */
static int sync_hold;
/* TRIAL08 (section 24): sync_active marks the sync veneer's
 * direct-drive loop so a nested synchronous read (from code
 * the driver step reaches) does not drive the driver
 * recursively; in_driver brackets the native CD driver step
 * itself (veneer calls it as a subroutine) so a synchronous
 * read issued from inside the driver never re-enters it. */
static int sync_active;
static int in_driver;

static uint32_t rd32(uint32_t addr) { return *(volatile uint32_t *)addr; }
static uint16_t rd16(uint32_t addr) { return *(volatile uint16_t *)addr; }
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

static void apply_volume(void)
{
    if (!voices_latched) return;
    ra_spu_voice_volume(&spu, voices[0],
                        (uint16_t)(scaled(player_vol, master_l) *
                                   fade_gain / 256u), 0);
    ra_spu_voice_volume(&spu, voices[1], 0,
                        (uint16_t)(scaled(player_vol, master_r) *
                                   fade_gain / 256u));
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
    if (player.playing) {
        sra_stop(&player, generation);
        route_a_diag[D_STOPS]++;
    }
    active_owner = -1;
    active_track = -1;
    route_a_diag[D_ACTIVE_TRACK] = 0xffffffffu;
    route_a_diag[D_ACTIVE_OWNER] = 0xffffffffu;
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

/* Key on a stream track whose cache holds loaded_blocks.
 * Head slots were loaded into the side head buffer (early
 * prefetch must not overwrite the playing stream's cache);
 * copy them into place first.  The old stream is stopped by
 * the caller / below before the copy matters. */
static int start_cached(int idx, int owner, uint32_t loaded_blocks)
{
    const struct ra_track_cfg *cfg = &ra_tracks[idx];
    struct sra_track track;
    {
        uint8_t *dst = (uint8_t *)RA_CACHE_BASE;
        const uint8_t *src = (const uint8_t *)RA_HEAD_BASE;
        uint32_t i, bytes = RA_HEAD_SLOTS * RA_SLOT_BLOCKS * 32u;
        if (player.playing) stop_stream();
        for (i = 0; i < bytes; i++) dst[i] = src[i];
    }
    fade_gain = fade_target = 256;
    fade_step = 0;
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
    prefill_wait = 1;
    if (sra_start(&player, &track, loaded_blocks, make_io(),
                  &generation) != SRA_OK) {
        prefill_wait = 0;
        route_a_diag[D_FAULTS]++;
        return -1;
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
    pending_adopted = 0;
    pending_head_ready = 0;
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
        loader_wanted = 1;
        return;
    }
    /* An unadopted prefetch failure must not stop the stream
     * still playing; Play will register the track afresh. */
    if (pending_adopted && player.playing) stop_stream();
    cancel_pending();
}

/* Native BGM manager (control block CONTROL, section 21):
 * +0x148 current BGM number, +0x149 command count, +0x14a load
 * state (1 = archive loading, 2 = SEQ/VAB loading), +0x14b play
 * state (0x80 idle, 0x81 playing, 0x82 fade-in, 0x83 fade-out,
 * 0x84 paused), +0x14c SEQ owner.  A track change enqueues
 * fade-out, archive load, SEQ/VAB load, start (Play hook),
 * volume -- Play always arrives with the new SEQ in the buffer.
 * The TRIAL04/05 tick SEQ scan therefore only raced the
 * manager's own stop/close/Play commands and is removed.
 *
 * What the manager does give us early is the target: cmd0
 * stores the BGM number at +0x148 and sets load state 1 before
 * the archive read is even queued.  Polling that in main
 * context lets the RAS2 head load overlap the native
 * fade/archive/SEQ/VAB sequence instead of starting after
 * Play.  BGM number -> archive index is the native byte table
 * at 0x80129568 (mostly identity, with exceptions). */
#define MGR_TRACK_TABLE 0x80129568u
static int manager_target_track(void)
{
    unsigned bgm = *(volatile uint8_t *)(CONTROL + 0x148u);
    unsigned load = *(volatile uint8_t *)(CONTROL + 0x14au);
    unsigned archive, i;
    route_a_diag[D_MANAGER] = bgm | (load << 8) |
        ((unsigned)*(volatile uint8_t *)(CONTROL + 0x14bu) << 16);
    if (!load || bgm >= 0x50u) return -1;
    archive = *(volatile uint8_t *)(MGR_TRACK_TABLE + bgm);
    for (i = 0; i < RA_TRACK_COUNT; i++)
        if (ra_tracks[i].kind == 1 &&
            ra_tracks[i].archive_index == archive)
            return (int)i;
    return -1;
}

static void begin_pending_stream(int idx, int owner, int mode,
                                 int loops)
{
    if (player.playing) stop_stream();
    cancel_pending();
    pending_track = idx;
    pending_owner = owner;
    pending_mode = mode;
    pending_loops = loops;
    pending_started = 0;
    pending_adopted = 1;
    pending_retries = 0;
    user_paused = 0;
    loader_wanted = 1;
    route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)idx;
}

/* Register an unadopted head prefetch.  The playing stream is
 * left alone: head slots land in the side buffer and issuing
 * pauses at the head until Play adopts the pending track. */
static void begin_early_prefetch(int idx)
{
    cancel_pending();
    pending_track = idx;
    pending_owner = -2; /* not the manager owner: stop/close
                         * hooks for the old cue must not
                         * cancel the prefetch */
    pending_started = 0;
    pending_adopted = 0;
    pending_retries = 0;
    loader_wanted = 1;
    route_a_diag[D_EARLY_PREFETCH]++;
    route_a_diag[D_CD_PENDING_TRACK] = (uint32_t)idx;
}

static void drive_loader(void)
{
    unsigned ev;
    if (io_depth > 0 || card_held) return; /* movie/card own CD */
    route_a_diag[D_CD_DRIVES]++;
    /* Early prefetch poll (main context only; see
     * ra_cd_drive_impl).  Start the head load as soon as the
     * manager names a target track, and abandon an unadopted
     * prefetch if the manager moved on to something else. */
    if (!sync_hold &&
        ra_route_ss_effective(&source_toggle, &st_override, 1)) {
        int mgr = manager_target_track();
        if (mgr >= 0 && mgr != active_track &&
            mgr != pending_track && sc_track < 0)
            begin_early_prefetch(mgr);
        else if (pending_track >= 0 && !pending_adopted &&
                 !pending_started && mgr != pending_track &&
                 sc_track < 0 &&
                 *(volatile uint8_t *)(CONTROL + 0x14au) == 0 &&
                 *(volatile uint8_t *)(CONTROL + 0x14bu) != 0x83u)
            cancel_pending();
    }
    if (loader_wanted &&
        (cd_loader.state == RA_CD_IDLE ||
         cd_loader.state == RA_CD_ERROR) &&
        pending_track >= 0) {
        const struct ra_track_cfg *cfg = &ra_tracks[pending_track];
        ra_cd_hw_set_file(cfg->file_id);
        route_a_diag[D_CD_FILE_ID] = cfg->file_id;
        route_a_diag[D_CD_BEGINS] += 1u << (pending_track * 8);
        /* file_lba 0: hw maps sector offsets by file ID.  Head
         * slots always land in the side buffer; start_cached
         * copies them into the cache. */
        if (ra_cd_begin_prefetch(&cd_loader, 0, cfg->file_sectors,
                                 cfg->total_blocks, RA_SLOT_BLOCKS,
                                 RA_HEAD_SLOTS, RA_CHUNK_SLOTS,
                                 (uint8_t *)RA_CACHE_BASE,
                                 (uint8_t *)RA_HEAD_BASE) != 0) {
            route_a_diag[D_CD_ERRORS]++;
            stream_fallback();
            return;
        }
        if (pending_adopted) ra_cd_adopt(&cd_loader);
        loader_wanted = 0;
        pending_tick = route_a_diag[D_TICKS];
    }
    cd_loader.hold_issue = sync_hold ? 1u : 0u;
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
            ra_fnv1a((const uint8_t *)RA_HEAD_BASE, 256u);
        if (pending_track >= 0 && !pending_started) {
            if (!pending_adopted) {
                pending_head_ready = 1;
            } else if (start_cached(pending_track, pending_owner,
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
        /* A chunk that timed out may still occupy its native
         * queue slot (retry state), wedging every native load
         * behind it; recover the slot before retrying or
         * giving up (section 24).  Header/geometry errors have
         * no slot in flight and recover nothing. */
        if (ra_cd_hw_recover_stuck())
            route_a_diag[D_CD_RECOVERIES]++;
        if (pending_track >= 0) stream_fallback();
    }
}

/* Main-context loader drive, called from the CD driver entry
 * veneer (ra_cd_driver) just before the native driver runs,
 * and from Play after registering a pending track.
 *
 * TRIAL05 drove the loader from the audio tick, which is
 * interrupt/callback context: issuing a chunk there called the
 * native queue API (slot allocator + pending-count
 * read-modify-write) while the main thread could be inside the
 * same API or inside the CD driver updating the same slot
 * state and pending count.  A lost pending increment or a
 * slot-state overwrite leaves the queue never idle (or the
 * chunk silently dropped), which matches the TRIAL05 switch
 * symptom: old track briefly, stop, then silence with input
 * alive.  The BGM manager runner and CD driver both run from
 * the main frame loop callback table, so driving the loader
 * here serializes issue/poll with every native queue user. */
void ra_cd_drive_impl(void)
{
    int cookie;
    in_driver = 1;
    if (!initialized || busy) return;
    cookie = ra_native_enter();
    busy = 1;
    drive_loader();
    busy = 0;
    if (cookie == 1) ra_native_leave();
}

/* Called by the CD driver veneer after the native driver step
 * returns (the veneer calls the step as a subroutine), so
 * in_driver brackets the whole native step (section 24). */
void ra_cd_drive_end_impl(void)
{
    in_driver = 0;
}

/* --- Manager-sequence short-circuit (section 23) ---
 *
 * The command table (0x801295b8) entries for cmd0/cmd1/cmd2
 * point here.  Native sequence for a cue request
 * (0x800e71b8): cmd5 fade-out, cmd0 archive load, cmd1 staged
 * SEQ/VAB load, cmd2 start (Play hook), cmd3 volume.  For a
 * kind-1 target with SS effective, cmd0 skips the archive
 * read (266-273KiB, 17 driver steps for the PoC tracks) and
 * starts the RAS2 head load instead; cmd1 waits for fade-out
 * completion and head arrival, then runs the native stop
 * block; cmd2 starts the stream directly, identified by BGM
 * number rather than SEQ hash.  SEQ/VAB are never loaded.
 *
 * Switch connection (future UI, section 9): the decision is
 * read once at cmd0 from ra_route_ss_effective(), i.e. the
 * sound-test override while it is active, else the global
 * toggle.  Options UI flips the global via
 * ra_set_ss_enabled(); sound-test entry/exit/flip call
 * ra_st_enter()/ra_st_exit()/ra_set_st_ss_enabled().  A flip
 * mid-sequence or mid-track applies at the next cue request;
 * a sound-test flip that should be heard immediately must
 * re-request the cue, which runs a fresh cmd0 decision.
 * PS-selected and non-target cues take the native handlers
 * with no resident interference beyond cancelling a stale
 * unadopted prefetch. */
void ra_stop_impl(int owner);
void ra_close_impl(int owner);

static void mgr_dequeue(void)
{
    unsigned count = *(volatile uint8_t *)(CONTROL + 0x149u);
    if (!count) return;
    /* Wrap at the ring-end ADDRESS CONTROL+0x118, as every
     * native handler computes it; TRIAL07 dereferenced it
     * (the last slot's command word), so a dequeue at the
     * ring end would not wrap (section 24). */
    *(volatile uint32_t *)(CONTROL + 0x14u) =
        ra_mgr_dequeue_next(rd32(CONTROL + 0x14u),
                            CONTROL + 0x18u, CONTROL + 0x118u);
    *(volatile uint8_t *)(CONTROL + 0x149u) =
        (uint8_t)(count - 1u);
}

static int sc_head_ready(void)
{
    return pending_track == sc_track &&
           (pending_head_ready || pending_started ||
            cd_loader.slots_loaded >= RA_HEAD_SLOTS);
}

int ra_cmd0_impl(void)
{
    unsigned bgm, archive;
    int idx, cookie;
    if (!initialized) return ra_native_cmd0();
    adopt_toggle_pokes();
    bgm = rd16(CONTROL + 0xeu);
    if (bgm >= 0x50u) bgm = 0;
    archive = *(volatile uint8_t *)(MGR_TRACK_TABLE + bgm);
    idx = ra_sc_decide(ra_tracks, RA_TRACK_COUNT, bgm, archive,
                       ra_route_ss_effective(&source_toggle,
                                             &st_override, 1));
    if (idx < 0) {
        sc_track = -1;
        route_a_diag[D_SC_TRACK] = 0xffffffffu;
        if (pending_track >= 0 && !pending_adopted &&
            !pending_started) {
            cookie = ra_native_enter();
            busy = 1;
            cancel_pending();
            busy = 0;
            if (cookie == 1) ra_native_leave();
        }
        return ra_native_cmd0();
    }
    cookie = ra_native_enter();
    busy = 1;
    sc_track = idx;
    sc_bgm = bgm;
    sc_wait_frames = 0;
    route_a_diag[D_SC_BEGINS]++;
    route_a_diag[D_SC_TRACK] = (uint32_t)idx;
    *(volatile uint8_t *)(CONTROL + 0x148u) = (uint8_t)bgm;
    wr16(CONTROL + 0x144u, 0);
    wr16(CONTROL + 0x146u, 0);
    *(volatile uint8_t *)(CONTROL + 0x14au) = 1;
    /* Keep an unadopted head prefetch for the same track (the
     * drive poll may have started it during a previous
     * sequence); otherwise register afresh.  A playing stream
     * is left alone until cmd1's stop block. */
    if (!(pending_track == idx && !pending_started &&
          !pending_adopted))
        begin_early_prefetch(idx);
    mgr_dequeue();
    drive_loader();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    return 1;
}

/* Convert a short-circuit sequence back to the native one by
 * queueing the archive read cmd0 skipped.  The cmd1 command
 * word still encodes stage 0, so the native handler picks the
 * sequence up next frame.  Returns 1 once the archive read is
 * queued; 0 while the native queue refuses it (retry). */
static int sc_escape_to_native(void)
{
    unsigned archive =
        *(volatile uint8_t *)(MGR_TRACK_TABLE + sc_bgm);
    if (ra_native_archive_load((int)archive, 0x801c0000,
                               0x30000) == 0)
        return 0;
    sc_track = -1;
    route_a_diag[D_SC_TRACK] = 0xffffffffu;
    route_a_diag[D_SC_ESCAPES]++;
    *(volatile uint8_t *)(CONTROL + 0x14au) = 1;
    return 1;
}

int ra_cmd1_impl(void)
{
    unsigned state;
    int cookie, owner, vab;
    if (!initialized || sc_track < 0) return ra_native_cmd1();
    state = *(volatile uint8_t *)(CONTROL + 0x14bu);
    if (pending_track != sc_track) {
        /* Head load failed and fallback cancelled the pending
         * track: convert back to the native sequence. */
        sc_escape_to_native();
        return 1;
    }
    if (state == 0x83u || !sc_head_ready()) {
        route_a_diag[D_SC_WAITS]++;
        if (++sc_wait_frames > route_a_diag[D_SC_WAIT_MAX])
            route_a_diag[D_SC_WAIT_MAX] = sc_wait_frames;
        if (ra_sc_wait_expired(sc_wait_frames)) {
            /* Head starved (or fade stuck) past the bound:
             * abandon the short-circuit rather than block the
             * manager queue indefinitely -- at boot the first
             * cue is a target track and title progress waits
             * behind this sequence (section 24).  Cancel the
             * prefetch first so the loader stops competing
             * with the native archive read; an in-flight chunk
             * settles through the loader's cancelling state. */
            cookie = ra_native_enter();
            busy = 1;
            cancel_pending();
            busy = 0;
            if (cookie == 1) ra_native_leave();
            sc_escape_to_native();
        }
        return 1; /* retry next frame, command stays queued */
    }
    cookie = ra_native_enter();
    busy = 1;
    if (state == 0x81u || state == 0x82u || state == 0x84u) {
        /* Native cmd1 stage-0 stop block, replicated: SE stop,
         * volume zero, stop/close the old owner, close its
         * VAB, manager back to idle.  Stop/close go through
         * our hooks so a playing stream stops; the pending
         * prefetch (owner -2) is untouched. */
        ra_native_se_stop_all();
        ra_native_se_stop(1);
        ra_native_se_stop(2);
        ra_native_se_stop(3);
        owner = (int)(int16_t)rd16(CONTROL + 0x14cu);
        wr16(CONTROL + 0x144u, 0);
        wr16(CONTROL + 0x146u, 0);
        if (owner != -1) {
            if (player.playing && active_owner == -1)
                stop_stream();
            ra_native_volume(owner, 0, 0);
            busy = 0;
            if (cookie == 1) ra_native_leave();
            ra_stop_impl(owner);
            ra_close_impl(owner);
            cookie = ra_native_enter();
            busy = 1;
        } else if (player.playing) {
            stop_stream();
        }
        wr16(CONTROL + 0x14cu, 0xffffu);
        vab = (int)(int16_t)rd16(CONTROL + 0x14eu);
        if (vab != -1) {
            ra_native_vab_close(vab);
            wr16(CONTROL + 0x14eu, 0xffffu);
        }
        *(volatile uint8_t *)(CONTROL + 0x14bu) = 0x80u;
    }
    *(volatile uint8_t *)(CONTROL + 0x14au) = 2;
    mgr_dequeue();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    return 1;
}

int ra_cmd2_impl(void)
{
    int cookie, idx;
    if (!initialized || sc_track < 0) return ra_native_cmd2();
    if (*(volatile uint8_t *)(CONTROL + 0x14au) != 2u) {
        route_a_diag[D_SC_WAITS]++;
        if (!ra_sc_wait_expired(++sc_wait_frames))
            return 1; /* cmd1 has not completed; retry */
        /* Inconsistent state past the bound: mirror the
         * native cmd2, which dequeues without starting when
         * the load state is not 2, rather than wedge the
         * manager queue (section 24). */
        route_a_diag[D_SC_ESCAPES]++;
        *(volatile uint8_t *)(CONTROL + 0x14au) = 0;
        sc_track = -1;
        route_a_diag[D_SC_TRACK] = 0xffffffffu;
        mgr_dequeue();
        return 1;
    }
    idx = sc_track;
    cookie = ra_native_enter();
    busy = 1;
    if (pending_track != idx) {
        /* Lost between cmd1 and cmd2 (loader error after head
         * arrival): no SEQ was loaded to fall back to, so end
         * the sequence silent with diag evidence rather than
         * wedging the manager queue. */
        route_a_diag[D_SC_ESCAPES]++;
        *(volatile uint8_t *)(CONTROL + 0x14au) = 0;
        *(volatile uint8_t *)(CONTROL + 0x14bu) = 0x80u;
        sc_track = -1;
        route_a_diag[D_SC_TRACK] = 0xffffffffu;
        mgr_dequeue();
        busy = 0;
        if (cookie == 1) ra_native_leave();
        return 1;
    }
    pending_owner = -1;
    pending_mode = 1;
    pending_loops = *(volatile uint8_t *)(CONTROL + 0xcu);
    pending_adopted = 1;
    user_paused = 0;
    route_a_diag[D_ADOPTIONS]++;
    route_a_diag[D_SC_STARTS]++;
    ra_cd_adopt(&cd_loader);
    if (pending_started && player.playing && active_track == idx) {
        active_owner = -1;
        route_a_diag[D_ACTIVE_OWNER] = 0xffffffffu;
    } else if (sc_head_ready()) {
        pending_head_ready = 0;
        if (start_cached(idx, -1,
                         ra_cd_loaded_blocks(&cd_loader)) == 0)
            pending_started = 1;
        else {
            route_a_diag[D_CD_ERRORS]++;
            route_a_diag[D_CD_START_FAILS]++;
            stream_fallback();
        }
    }
    drive_loader();
    *(volatile uint8_t *)(CONTROL + 0x14au) = 0;
    *(volatile uint8_t *)(CONTROL + 0x14bu) = 0x81u;
    sc_track = -1;
    route_a_diag[D_SC_TRACK] = 0xffffffffu;
    mgr_dequeue();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    return 1;
}

/* Synchronous-read veneer target (section 23).  The native
 * synchronous read (0x8005a6ac) returns -1 unless the CD
 * driver is in queue state 2, and callers may ignore the
 * result.  While a stream chunk executes the driver sits in
 * state 3, and TRIAL06 re-issued the next chunk at the driver
 * entry before any other main-loop code ran, so a synchronous
 * read (options-screen transition load) could be refused on
 * every frame for the whole track load: the options screen
 * never opened.  The old bounded spin could not help because
 * the driver advances only from the main loop the spin was
 * blocking.
 *
 * Instead: hold new chunk issuing, then drive the native CD
 * driver directly (its hooked entry polls the loader with the
 * hold set, then steps the native state machine) until our
 * slot settles.  The native read then queues ahead of the
 * next chunk; the loader yields while native work is pending,
 * as usual.  Bounded: a chunk is two driver steps, promotion
 * and completion a few more; the bound only guards against a
 * wedged slot, in which case the native -1 behaviour is
 * unchanged.
 *
 * TRIAL08 narrowing (section 24): TRIAL07 drove until state 2
 * unconditionally, i.e. also through unrelated native queue
 * work pending behind our chunk, from an arbitrary main-loop
 * context, and with no guard against a synchronous read
 * issued from inside the driver step itself re-entering the
 * driver.  Now the loop drives only while our slot is active
 * (plus the one step that returns an empty queue to state 2;
 * ra_sync_should_drive), and never drives recursively:
 * sync_active covers nesting through this veneer, in_driver
 * covers entry from inside the native driver step.  In both
 * nested cases the hold is still set so the loader stops
 * issuing, and the native read keeps its original -1/retry
 * behaviour for that frame. */
void ra_sync_wait_impl(void)
{
    unsigned step;
    if (!initialized || busy || !ra_cd_hw_our_slot_active()) return;
    if (sync_active || in_driver) {
        /* No hold here: nobody would clear it on the in_driver
         * path.  The caller's next-frame retry reaches the
         * veneer from main context and drives then. */
        route_a_diag[D_SYNC_NESTED]++;
        return;
    }
    route_a_diag[D_SYNC_WAITS]++;
    sync_hold = 1;
    sync_active = 1;
    for (step = 0; step < 64u; step++) {
        if (!ra_sync_should_drive(ra_cd_hw_our_slot_active(),
                                  rd32(0x8014fec8u),
                                  rd32(0x8014fec8u + 4u)))
            break;
        ra_native_cd_driver();
        route_a_diag[D_SYNC_STEPS]++;
    }
    if (ra_cd_hw_our_slot_active())
        route_a_diag[D_SYNC_TIMEOUTS]++;
    sync_active = 0;
    sync_hold = 0;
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
    ra_override_init(&st_override);
    route_a_st_override_active = 0;
    route_a_st_ss_enabled = 0;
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
    sc_track = -1;
    sc_wait_frames = 0;
    sync_hold = 0;
    sync_active = 0;
    in_driver = 0;
    route_a_diag[D_SC_TRACK] = 0xffffffffu;
    fade_gain = fade_target = 256;
    fade_step = 0;
    route_a_diag[D_CD_PENDING_TRACK] = 0xffffffffu;
    for (i = 0; i < RA_TRACK_COUNT; i++) {
        struct sra_track track;
        if (ra_tracks[i].kind == 1) {
            /* Point an unused native file ID at the stream file
             * before the CD driver's initial search pass caches
             * location/size.  Only claim IDs whose name entry is
             * still the empty string and whose RAM-archive
             * pointer is -1 (CD file), as analysed. */
            uint32_t id = ra_tracks[i].file_id;
            volatile uint32_t *name_slot =
                (volatile uint32_t *)(0x801296bcu + id * 4u);
            volatile uint32_t *ram_slot =
                (volatile uint32_t *)(0x8012963cu + id * 4u);
            if (ra_tracks[i].total_blocks <= ra_tracks[i].intro_blocks ||
                !ra_tracks[i].pitch || ra_tracks[i].pitch > 0x3fffu)
                return 0;
            if (*ram_slot == 0xffffffffu && *name_slot &&
                *(const uint8_t *)*name_slot == 0) {
                *name_slot = (uint32_t)ra_stream_names[i];
                route_a_diag[D_NAME_INJECT] |= 1u << i;
            }
        } else if (parse_ras(&ra_tracks[i], &track) != 0) {
            return 0;
        }
    }
    initialized = 1;
    route_a_diag[D_INIT] = 1;
    route_a_diag[D_ACTIVE_TRACK] = 0xffffffffu;
    route_a_diag[D_ACTIVE_OWNER] = 0xffffffffu;
    return 1;
}

void ra_play_impl(int owner, int mode, int loops)
{
    int cookie, idx = -1;
    uint32_t word0 = rd32(SEQ_BASE);
    route_a_diag[D_PLAYS]++;
    if (word0 > 8u && word0 <= 49152u &&
        rd32(SEQ_BASE + 8u) == 0x53455170u /* pQES */) {
        route_a_diag[D_SEQ_SIZE] = word0 - 8u;
        route_a_diag[D_SEQ_HASH] =
            ra_fnv1a((const uint8_t *)(SEQ_BASE + 8u), word0 - 8u);
        idx = ra_cue_match(ra_tracks, RA_TRACK_COUNT,
                           (const uint8_t *)(SEQ_BASE + 8u), word0 - 8u);
    }
    route_a_diag[D_PLAY_IDX] = (uint32_t)idx;
    adopt_toggle_pokes();
    if (!ra_route_ss_effective(&source_toggle, &st_override, idx >= 0) ||
        !valid_owner(owner)) {
        if (idx >= 0 &&
            !ra_route_ss_effective(&source_toggle, &st_override, 1))
            route_a_diag[D_TOGGLE_NATIVE_PLAYS]++;
        cookie = ra_native_enter();
        busy = 1;
        /* A native Play supersedes any playing stream, including
         * when the toggle was flipped OFF mid-track: the switch
         * lands here, at the next track start, not at flip time. */
        if (player.playing) stop_stream();
        cancel_pending();
        busy = 0;
        if (cookie == 1) ra_native_leave();
        route_a_diag[D_NATIVE_PLAYS]++;
        if (owner >= 0) ra_native_play(owner, mode, loops);
        return;
    }
    if (ra_tracks[idx].kind == 1) {
        /* Register and return; the main-context loader drive
         * keys on at head arrival.  Play never blocks on CD.
         * An early prefetch for this track is adopted in place
         * instead of restarted: the head may already be
         * resident, in which case playback starts now. */
        cookie = ra_native_enter();
        busy = 1;
        if (idx == pending_track && !pending_started) {
            pending_owner = owner;
            pending_mode = mode;
            pending_loops = loops;
            pending_adopted = 1;
            user_paused = 0;
            route_a_diag[D_ADOPTIONS]++;
            ra_cd_adopt(&cd_loader);
            if (pending_head_ready) {
                pending_head_ready = 0;
                if (start_cached(idx, owner,
                                 ra_cd_loaded_blocks(&cd_loader)) == 0)
                    pending_started = 1;
                else {
                    route_a_diag[D_CD_ERRORS]++;
                    route_a_diag[D_CD_START_FAILS]++;
                    stream_fallback();
                }
            }
        } else if (idx == pending_track && pending_started &&
                   player.playing && active_track == idx) {
            active_owner = owner;
            pending_owner = owner;
            route_a_diag[D_ACTIVE_OWNER] = (uint32_t)owner;
        } else {
            begin_pending_stream(idx, owner, mode, loops);
        }
        drive_loader();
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
    if (player.playing && owner == active_owner) stop_stream();
    if (owner == pending_owner) cancel_pending();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    if (owner >= 0) ra_native_stop(owner);
}

void ra_close_impl(int owner)
{
    int cookie = ra_native_enter();
    busy = 1;
    if (player.playing && owner == active_owner) stop_stream();
    if (owner == pending_owner) cancel_pending();
    busy = 0;
    if (cookie == 1) ra_native_leave();
    if (owner >= 0) ra_native_close(owner);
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
    } else if (owner >= 0) {
        ra_native_pause(owner);
    }
}

void ra_resume_impl(int owner)
{
    /* Hooked at both native resume sites: the pause/resume
     * toggle (cmd4) and the fade-in handler (cmd6), which
     * TRIAL05 did not hook, so a fade-in resume never reached
     * the stream.  No SEQ identification here: a track change
     * always arrives as Play (section 21). */
    route_a_diag[D_RESUME_CALLS]++;
    if (owner == pending_owner && !pending_started) {
        user_paused = 0;
    } else if (player.playing && owner == active_owner) {
        int cookie = ra_native_enter();
        busy = 1;
        user_paused = 0;
        apply_pause();
        busy = 0;
        if (cookie == 1) ra_native_leave();
    } else if (owner >= 0) {
        ra_native_resume(owner);
    }
}

/* Fade hooks at the manager's crescendo (fade-out, cmd5) and
 * decrescendo (fade-in, cmd6) call sites.  Duration is in
 * manager frames (the +0xa counter); the stream gain ramps in
 * the audio tick over the same count.  Native call always
 * runs: the native SEQ volume must follow the manager state
 * machine regardless of which source is audible. */
/* Native crescendo/decrescendo take (owner, volume, duration):
 * the manager call sites load a1 with the volume byte (+0xc)
 * and a2 with the computed frame count.  TRIAL06 declared two
 * arguments and ramped over a1; a2 survived only because the
 * compiled impl never touched it.  Declare all three and ramp
 * over the real duration. */
void ra_fade_out_impl(int owner, int volume, int duration)
{
    route_a_diag[D_FADE_OUTS]++;
    if (player.playing && owner == active_owner && duration > 0) {
        fade_target = 0;
        fade_step = (fade_gain + (unsigned)duration - 1u) /
                    (unsigned)duration;
        if (!fade_step) fade_step = 1;
    }
    if (owner >= 0) ra_native_crescendo(owner, volume, duration);
}

void ra_fade_in_impl(int owner, int volume, int duration)
{
    route_a_diag[D_FADE_INS]++;
    if (player.playing && owner == active_owner && duration > 0) {
        fade_target = 256;
        fade_step = (256u - fade_gain + (unsigned)duration - 1u) /
                    (unsigned)duration;
        if (!fade_step) fade_step = 1;
    }
    if (owner >= 0) ra_native_decrescendo(owner, volume, duration);
}

void ra_volume_impl(int owner, int left, int right)
{
    if (owner >= 0) ra_native_volume(owner, left, right);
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
    /* Only hooked in the manager start handler, immediately
     * before Play: stop the old stream but keep an early
     * prefetch for Play to adopt.  A native/toggle-off Play
     * cancels the pending track on its own path. */
    int cookie = ra_native_enter();
    busy = 1;
    if (player.playing &&
        (pending_started || active_track == pending_track))
        stop_stream();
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
    /* Reflect direct pokes in diagnostics; never act on the toggle
     * here, so a mid-track flip leaves the stream playing. */
    adopt_toggle_pokes();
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
    /* No loader drive or SEQ scan here: the tick is interrupt
     * context and must not call the native CD queue API
     * (ra_cd_drive_impl, main context).  Fade ramp only. */
    if (fade_gain != fade_target) {
        if (fade_gain < fade_target) {
            fade_gain += fade_step;
            if (fade_gain > fade_target) fade_gain = fade_target;
        } else {
            fade_gain = fade_gain > fade_step
                            ? fade_gain - fade_step : 0;
            if (fade_gain < fade_target) fade_gain = fade_target;
        }
        if (player.playing) apply_volume();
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
