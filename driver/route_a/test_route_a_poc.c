/* Host tests for Route A PoC-A parts: SPU register layer against a
 * fake MMIO array, cue identification, ring polling arithmetic and
 * pause refinement in the ring model.  No hardware is touched. */
#include <stdio.h>
#include <string.h>
#include "srwf_route_a.h"
#include "route_a_spu.h"
#include "route_a_cue.h"

static int failures;
#define CHECK(cond)                                                     \
    do {                                                                \
        if (!(cond)) {                                                  \
            printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #cond);       \
            failures++;                                                 \
        }                                                               \
    } while (0)

static uint16_t fake_spu[0x200];
static uint32_t fake_dma[16];

static void test_spu(void)
{
    struct ra_spu s;
    uint8_t data[128];
    unsigned i;
    memset(fake_spu, 0, sizeof fake_spu);
    memset(fake_dma, 0, sizeof fake_dma);
    for (i = 0; i < sizeof data; i++) data[i] = (uint8_t)i;
    ra_spu_init(&s, fake_spu, fake_dma, 0);
    s.poll_limit = 100;

    ra_spu_voice_setup(&s, 22, 0x60000, 0x1000, 0x3fff, 0);
    CHECK(fake_spu[22 * 8 + 0] == 0x3fff);
    CHECK(fake_spu[22 * 8 + 1] == 0);
    CHECK(fake_spu[22 * 8 + 2] == 0x1000);
    CHECK(fake_spu[22 * 8 + 3] == 0x60000 / 8);
    CHECK(fake_spu[22 * 8 + 7] == 0x60000 / 8);
    ra_spu_key_on(&s, (1u << 22) | (1u << 23));
    CHECK(fake_spu[0x0c4] == 0);            /* KON lo untouched */
    CHECK(fake_spu[0x0c5] == 0xc0);         /* KON hi bits 6,7 */
    ra_spu_key_off(&s, 1u << 22);
    CHECK(fake_spu[0x0c7] == 0x40);         /* KOF hi bit 6 */

    fake_spu[0x0c8] = 0xffff; fake_spu[0x0c9] = 0xff;
    fake_spu[0x0ca] = 0xffff; fake_spu[0x0cb] = 0xff;
    fake_spu[0x0cc] = 0xffff; fake_spu[0x0cd] = 0xff;
    ra_spu_clear_masks(&s, (1u << 22) | (1u << 23));
    CHECK(fake_spu[0x0c8] == 0xffff && fake_spu[0x0c9] == 0x3f);
    CHECK(fake_spu[0x0cb] == 0x3f && fake_spu[0x0cd] == 0x3f);

    /* LSAX is halfword 7 (+14); halfword 6 (+12) is ENVX, the
     * envelope level.  TRIAL02 read +12 as a playhead: ENVX is
     * constant at sustain, so no slot completed and the ring
     * repeated.  Pin both registers so the mock cannot share
     * that mistake again. */
    fake_spu[22 * 8 + 6] = 0x7fff; /* ENVX at sustain */
    fake_spu[22 * 8 + 7] = (uint16_t)(0x61230 / 8);
    CHECK(ra_spu_repeat_addr(&s, 22) == 0x61230);
    ra_spu_set_repeat_addr(&s, 22, 0x60000);
    CHECK(fake_spu[22 * 8 + 7] == 0x60000 / 8);
    CHECK(fake_spu[22 * 8 + 6] == 0x7fff); /* ENVX untouched */

    /* CPU write: SPUCNT mode set then restored, data streamed. */
    fake_spu[0x0d5] = 0x8000; /* SPU enable, mode 0 */
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == 0);
    CHECK(fake_spu[0x0d3] == 0x60000 / 8);
    CHECK(fake_spu[0x0d5] == 0x8000);
    CHECK(fake_spu[0x0d4] == (uint16_t)(data[126] | (data[127] << 8)));

    /* Native DMA busy: defer without writing. */
    fake_dma[2] = 0x01000000u;
    fake_spu[0x0d4] = 0xbeef;
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == -1);
    CHECK(fake_spu[0x0d4] == 0xbeef);
    CHECK(s.busy_defers == 1);
    fake_dma[2] = 0;

    /* DMA path with a stuck CHCR: timeout, abort, CPU fallback. */
    s.use_dma = 1;
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == 0);
    CHECK(s.dma_timeouts == 1);
    CHECK(fake_dma[2] == 0); /* aborted */
    CHECK(fake_dma[1] == ((128u / 64u) << 16 | 16u));
    CHECK(fake_spu[0x0d5] == 0x8000);
    CHECK(fake_spu[0x0d4] == (uint16_t)(data[126] | (data[127] << 8)));

    /* SPU IRQ feedback (TRIAL06): IRQA is halfword 0x0d2
     * (0x1f801da4), ATTR bit6 enable/acknowledge, STATX bit6
     * flag.  Pin the indices so the mock cannot share an
     * off-by-one-register mistake. */
    fake_spu[0x0d5] = 0x8000; /* SPU enable, IRQ disabled */
    fake_spu[0x0d7] = 0;
    ra_spu_irq_arm(&s, 0x60800);
    CHECK(fake_spu[0x0d2] == 0x60800 / 8);
    CHECK(fake_spu[0x0d5] == 0x8040);
    CHECK(ra_spu_irq_addr(&s) == 0x60800);
    CHECK(ra_spu_irq_pending(&s) == 0);
    fake_spu[0x0d7] = 0x0040; /* hardware sets IRQ9 flag */
    CHECK(ra_spu_irq_pending(&s) == 1);
    ra_spu_irq_ack(&s);
    CHECK(fake_spu[0x0d5] == 0x8000); /* ack clears enable only */
    ra_spu_irq_arm(&s, 0x61000);
    CHECK(fake_spu[0x0d2] == 0x61000 / 8 && fake_spu[0x0d5] == 0x8040);
    ra_spu_irq_ack(&s);

    /* Bounds. */
    CHECK(ra_spu_write(&s, 0x60008, data, sizeof data, 0) == -1);
    CHECK(ra_spu_write(&s, 512u * 1024u - 64u, data, sizeof data, 0) == -1);
}

static void test_cue(void)
{
    static const uint8_t seq_a[] = "pQES....track-a-seq-bytes";
    static const uint8_t seq_b[] = "pQES....track-b-seq-bytes!";
    struct ra_track_cfg cfg[2];
    memset(cfg, 0, sizeof cfg);
    cfg[0].archive_index = 5;
    cfg[0].seq_size = sizeof seq_a - 1;
    cfg[0].seq_fnv1a = ra_fnv1a(seq_a, sizeof seq_a - 1);
    cfg[1].archive_index = 45;
    cfg[1].seq_size = sizeof seq_b - 1;
    cfg[1].seq_fnv1a = ra_fnv1a(seq_b, sizeof seq_b - 1);
    CHECK(ra_cue_match(cfg, 2, seq_a, sizeof seq_a - 1) == 0);
    CHECK(ra_cue_match(cfg, 2, seq_b, sizeof seq_b - 1) == 1);
    CHECK(ra_cue_match(cfg, 2, seq_a, sizeof seq_b - 1) == -1);
    CHECK(ra_cue_match(cfg, 2, seq_b, 0) == -1);

    /* Incremental scan: budget-bounded steps must reproduce
     * the whole-SEQ identification, repeat cycles, restart on
     * size change, and report no-match for a buffer swapped
     * mid-cycle (the next cycle then identifies it). */
    {
        struct ra_seq_scan scan;
        int rc = -2, steps = 0;
        ra_seq_scan_reset(&scan);
        while (rc == -2 && steps < 100) {
            rc = ra_seq_scan_step(&scan, cfg, 2, seq_b,
                                  sizeof seq_b - 1, 4);
            steps++;
        }
        CHECK(rc == 1);
        CHECK(steps == (int)((sizeof seq_b - 1 + 3) / 4));
        /* Next cycle repeats the identification. */
        rc = -2;
        while (rc == -2)
            rc = ra_seq_scan_step(&scan, cfg, 2, seq_b,
                                  sizeof seq_b - 1, 1024);
        CHECK(rc == 1);
        /* Size change mid-cycle restarts on the new SEQ. */
        CHECK(ra_seq_scan_step(&scan, cfg, 2, seq_b,
                               sizeof seq_b - 1, 4) == -2);
        rc = -2;
        while (rc == -2)
            rc = ra_seq_scan_step(&scan, cfg, 2, seq_a,
                                  sizeof seq_a - 1, 4);
        CHECK(rc == 0);
        /* Same-size swap mid-cycle: mixed hash matches
         * nothing; the following cycle identifies seq_b. */
        {
            static const uint8_t seq_c[] = "pQES....track-c-seq-bytes!";
            struct ra_track_cfg cfg_c = cfg[1];
            cfg_c.seq_fnv1a = ra_fnv1a(seq_c, sizeof seq_c - 1);
            ra_seq_scan_reset(&scan);
            CHECK(ra_seq_scan_step(&scan, &cfg_c, 1, seq_c,
                                   sizeof seq_c - 1, 8) == -2);
            rc = -2;
            while (rc == -2)
                rc = ra_seq_scan_step(&scan, &cfg_c, 1, seq_b,
                                      sizeof seq_b - 1, 8);
            CHECK(rc == -1);
            rc = -2;
            while (rc == -2)
                rc = ra_seq_scan_step(&scan, &cfg_c, 1, seq_c,
                                      sizeof seq_c - 1, 8);
            CHECK(rc == 0);
        }
        CHECK(ra_seq_scan_step(&scan, cfg, 2, seq_a, 0, 4) == -1);
        CHECK(ra_seq_scan_step(&scan, cfg, 2, seq_a,
                               sizeof seq_a - 1, 0) == -1);
    }

    /* Unidentified-Play watch decision: unchanged buffer waits
     * (previous target SEQ must not restart), changed-to-target
     * follows, changed-to-native clears, expiry clears even if
     * unchanged, and an invalid snapshot (size/hash 0) follows
     * the first valid target that lands. */
    CHECK(ra_watch_decide(12720, 0xbd3203eeu, 12720, 0xbd3203eeu,
                          0, 0) == RA_WATCH_WAIT);
    CHECK(ra_watch_decide(12720, 0xbd3203eeu, 12720, 0xbd3203eeu,
                          0, 1) == RA_WATCH_CLEAR);
    CHECK(ra_watch_decide(12720, 0xbd3203eeu, 14336, 0x07238623u,
                          1, 0) == RA_WATCH_FOLLOW);
    CHECK(ra_watch_decide(12720, 0xbd3203eeu, 21844, 0x24ee271du,
                          -1, 0) == RA_WATCH_CLEAR);
    CHECK(ra_watch_decide(0, 0, 14336, 0x07238623u, 1, 0) ==
          RA_WATCH_FOLLOW);
    CHECK(ra_watch_decide(0, 0, 0, 0, -1, 0) == RA_WATCH_WAIT);
    /* Same size, different hash is still a change. */
    CHECK(ra_watch_decide(14336, 0x11111111u, 14336, 0x07238623u,
                          1, 0) == RA_WATCH_FOLLOW);

    /* Fade gain: a 127-frame fade spans the full 127 ticks
     * (not 86 from a rounded-up integer step), is monotonic,
     * reaches the target exactly at tick 127, and a zero-frame
     * fade lands on the target immediately. */
    {
        unsigned prev = 256, n;
        CHECK(ra_fade_gain_at(256, 0, 127, 0) == 256);
        CHECK(ra_fade_gain_at(256, 0, 127, 63) == 130);
        CHECK(ra_fade_gain_at(256, 0, 127, 126) == 3);
        CHECK(ra_fade_gain_at(256, 0, 127, 127) == 0);
        for (n = 1; n <= 127; n++) {
            unsigned g = ra_fade_gain_at(256, 0, 127, n);
            CHECK(g <= prev);
            prev = g;
        }
        CHECK(prev == 0);
        CHECK(ra_fade_gain_at(0, 256, 127, 63) == 126);
        CHECK(ra_fade_gain_at(0, 256, 127, 127) == 256);
        CHECK(ra_fade_gain_at(256, 0, 0, 1) == 0);
        CHECK(ra_fade_gain_at(10, 10, 127, 50) == 10);
    }
}

static void test_sched(void)
{
    struct ra_tick_sched sc;
    unsigned i, total = 0;
    /* PoC geometry: slot 512 blocks = 14336 samples; pitch
     * 0x1000 consumes 735 samples per nominal 60Hz tick, so a
     * slot completes every 14336/735 = 19.50 ticks.  First
     * completion lands on tick 20 (20*735=14700 >= 14336),
     * second on tick 40 (29400 >= 28672), third on tick 59
     * (43365 >= 43008): the rational accumulator must reproduce
     * exactly that cadence with no drift. */
    ra_tick_sched_init(&sc, 512, 0x1000);
    for (i = 1; i <= 59; i++) {
        unsigned done = ra_tick_sched_update(&sc);
        total += done;
        if (i == 19) CHECK(total == 0);
        if (i == 20) CHECK(total == 1);
        if (i == 39) CHECK(total == 1);
        if (i == 40) CHECK(total == 2);
        if (i == 58) CHECK(total == 2);
        if (i == 59) CHECK(total == 3);
    }
    CHECK(sc.ticks == 59 && sc.slots_done == 3);
    /* One hour of ticks: 216000 ticks * 735 samples = 158760000
     * samples = 11074.22 slots; slots_done must be 11074, i.e.
     * the accumulator neither drifts nor double-counts. */
    ra_tick_sched_init(&sc, 512, 0x1000);
    total = 0;
    for (i = 0; i < 216000; i++) total += ra_tick_sched_update(&sc);
    CHECK(total == 11074 && sc.slots_done == 11074);
    /* Half pitch (32kHz-class track) consumes half as fast:
     * first slot at tick 40 (40*367.5=14700). */
    ra_tick_sched_init(&sc, 512, 0x0800);
    total = 0;
    for (i = 1; i <= 40; i++) total += ra_tick_sched_update(&sc);
    CHECK(total == 1);
    /* Re-init (key-on / resume) resets the estimate. */
    ra_tick_sched_init(&sc, 512, 0x1000);
    CHECK(sc.ticks == 0 && sc.slots_done == 0 && sc.acc == 0);
}

/* Model pause refinement with a recording io. */
static uint8_t chan_l[64 * 16], chan_r[64 * 16];
static int rec_write(void *ctx, unsigned ch, uint32_t off,
                     const uint8_t *data, uint32_t bytes)
{
    (void)ctx; (void)ch; (void)off; (void)data; (void)bytes;
    return 0;
}
static void rec_key(void *ctx, uint16_t pitch) { (void)ctx; (void)pitch; }
static void rec_off(void *ctx) { (void)ctx; }
static void rec_vol(void *ctx, uint16_t l, uint16_t r)
{
    (void)ctx; (void)l; (void)r;
}

static void test_refine(void)
{
    struct sra_player p;
    struct sra_track t;
    struct sra_io io;
    uint32_t gen = 0;
    memset(chan_l, 0x11, sizeof chan_l);
    memset(chan_r, 0x22, sizeof chan_r);
    t.left = chan_l; t.right = chan_r;
    t.intro_blocks = 8; t.total_blocks = 64; t.pitch = 0x1000; t.layout = 0;
    io.context = 0; io.spu_write = rec_write; io.key_on = rec_key;
    io.key_off = rec_off; io.set_volume = rec_vol;
    sra_init(&p, 32, 8);
    CHECK(sra_start(&p, &t, 64, io, &gen) == SRA_OK);
    CHECK(sra_on_slot_done(&p, gen) == SRA_OK); /* played 8 */
    CHECK(p.abs_played == 8);
    CHECK(sra_refine_played(&p, gen, 11) == SRA_OK);
    CHECK(p.abs_played == 11);
    CHECK(sra_refine_played(&p, gen, 99) == SRA_INVALID);
    CHECK(sra_pause(&p, gen) == SRA_OK);
    CHECK(sra_resume(&p, gen) == SRA_OK);
    CHECK(p.abs_copied >= 11); /* restart copies from refined point */
    CHECK(sra_stop(&p, gen) == SRA_OK);
}

static void test_toggle(void)
{
    struct ra_source_toggle t;
    int playing_ss; /* route decided at the current track's Play */
    /* SS selected: matched cue streams, unmatched (incl. native-only
     * slots) stays native. */
    ra_toggle_init(&t, 1);
    CHECK(t.ss_enabled == 1 && t.switches == 0);
    CHECK(ra_toggle_route_ss(&t, 1) == 1);
    CHECK(ra_toggle_route_ss(&t, 0) == 0);
    playing_ss = ra_toggle_route_ss(&t, 1);
    /* Flip OFF mid-track: current track keeps its route; the next
     * Play of even a matched cue goes native. */
    CHECK(ra_toggle_set(&t, 0) == 1);
    CHECK(playing_ss == 1);
    CHECK(ra_toggle_route_ss(&t, 1) == 0);
    CHECK(ra_toggle_route_ss(&t, 0) == 0);
    /* Redundant set is not a switch. */
    CHECK(ra_toggle_set(&t, 0) == 0);
    CHECK(t.switches == 1);
    /* Flip back ON mid-native-track: next matched Play streams. */
    playing_ss = ra_toggle_route_ss(&t, 1);
    CHECK(ra_toggle_set(&t, 1) == 1);
    CHECK(playing_ss == 0);
    CHECK(ra_toggle_route_ss(&t, 1) == 1);
    CHECK(t.switches == 2);
    /* PS default at boot: OFF until SS is selected. */
    ra_toggle_init(&t, 0);
    CHECK(t.ss_enabled == 0 && ra_toggle_route_ss(&t, 1) == 0);
    /* Any nonzero value normalizes to ON. */
    CHECK(ra_toggle_set(&t, 7) == 1 && t.ss_enabled == 1);
}

static void test_config_flags(void)
{
    /* Options "sound" bit4: 0 = SS, 1 = PS (boot default).
     * Other config bits must not affect the mapping. */
    CHECK(ra_ss_from_config_flags(0) == 1);
    CHECK(ra_ss_from_config_flags(0x10u) == 0);
    CHECK(ra_ss_from_config_flags(0xffffffefu) == 1);
    CHECK(ra_ss_from_config_flags(0xffffffffu) == 0);
    CHECK(ra_ss_from_config_flags(0x20u | 0x80u | 0x100u) == 1);
    CHECK(ra_ss_from_config_flags(0x10u | 0x20u | 0x80u) == 0);
}


/* Full tick-scheduled streaming simulation at real geometry
 * (ring 2048 blocks, slot 512): a fake playhead advances 735
 * samples per tick (nominal 60Hz, pitch 0x1000), the end+repeat
 * block jumps to the repeat address, and ticks feed the
 * scheduler and refill.  The repeat address is the ring start
 * and never moves: only ring block 0 carries a loop-start flag,
 * and LSAX is never written after key-on.  This models the
 * TRIAL04 design against the two hardware facts that broke
 * TRIAL02/03 -- no current-address register (voice +12 is
 * ENVX), and LSAX writes latching loop-start updates until
 * key-on (PSXSPX; DuckStation ignore_loop_address) -- neither
 * of which the mock needs to share for the test to pass: the
 * scheduler input is tick count only.  The played source
 * sequence must stay continuous across ring laps and the
 * intro->loop wrap. */
static uint8_t sim_ring[2][2048 * 16];
static int sim_write(void *ctx, unsigned ch, uint32_t off,
                     const uint8_t *data, uint32_t bytes)
{
    (void)ctx;
    memcpy(sim_ring[ch] + off, data, bytes);
    return 0;
}
static void test_tick_stream(void)
{
    struct sra_player p;
    struct sra_track t;
    struct sra_io io;
    struct ra_tick_sched sched;
    uint32_t gen = 0, abs_block;
    unsigned pos = 0;       /* playhead block in ring */
    unsigned repeat = 0;    /* repeat address, ring start */
    unsigned sample_acc = 0;
    static uint8_t l[5000 * 16], r[5000 * 16];
    unsigned i;
    for (i = 0; i < 5000; i++) {
        memset(l + i * 16, 0, 16);
        memset(r + i * 16, 0, 16);
        l[i * 16 + 2] = r[i * 16 + 2] = (uint8_t)i;
        l[i * 16 + 3] = r[i * 16 + 3] = (uint8_t)(i >> 8);
    }
    t.left = l; t.right = r;
    t.intro_blocks = 1000; t.total_blocks = 5000; t.pitch = 0x1000; t.layout = 0;
    io.context = 0; io.spu_write = sim_write; io.key_on = rec_key;
    io.key_off = rec_off; io.set_volume = rec_vol;
    sra_init(&p, 2048, 512);
    CHECK(sra_start(&p, &t, 5000, io, &gen) == SRA_OK);
    ra_tick_sched_init(&sched, 512, 0x1000);
    for (abs_block = 0; abs_block < 30000; abs_block++) {
        unsigned expect = abs_block < 5000
                              ? abs_block
                              : 1000 + (abs_block - 5000) % 4000;
        unsigned got_l = sim_ring[0][pos * 16 + 2] |
                         (sim_ring[0][pos * 16 + 3] << 8);
        unsigned got_r = sim_ring[1][pos * 16 + 2] |
                         (sim_ring[1][pos * 16 + 3] << 8);
        if (got_l != expect || got_r != expect) {
            printf("FAIL tick stream abs %u pos %u got %u/%u "
                   "expect %u\n", abs_block, pos, got_l, got_r, expect);
            failures++;
            break;
        }
        /* Hardware: loop-start flag copies block addr to the
         * repeat address; end+repeat jumps there.  Only ring
         * block 0 has the flag, so repeat stays 0. */
        if (sim_ring[0][pos * 16 + 1] & 4) repeat = pos;
        if (sim_ring[0][pos * 16 + 1] & 1)
            pos = repeat;
        else
            pos = (pos + 1) % 2048;
        /* One tick per 735 samples = 26.25 blocks. */
        sample_acc += 28;
        while (sample_acc >= 735) {
            unsigned refills, k;
            sample_acc -= 735;
            refills = ra_tick_sched_update(&sched);
            for (k = 0; k < refills; k++)
                CHECK(sra_on_slot_done(&p, gen) == SRA_OK);
        }
    }
    CHECK(p.underruns == 0);
    CHECK(sra_stop(&p, gen) == SRA_OK);
}

static void test_desync(void)
{
    /* Healthy cadence: a hit every 19.5 ticks at pitch 0x1000
     * (fewer when tick supply drops) never reaches the 56-tick
     * timeout, which sits between one slot interval and one
     * ring lap (78 ticks). */
    CHECK(!ra_refill_desynced(1000, 981, 10, 56));
    CHECK(!ra_refill_desynced(1000, 944, 10, 56));
    /* A poll gap that collapsed two or more boundaries into
     * the latched flag: the re-armed boundary is behind the
     * playhead, so no hit arrives for up to a full lap. */
    CHECK(ra_refill_desynced(1000, 943, 10, 56));
    CHECK(ra_refill_desynced(1000, 900, 1, 56));
    /* A flag that never fired is the watchdog fallback case,
     * not a lost boundary, however long the gap. */
    CHECK(!ra_refill_desynced(100000, 0, 0, 56));
    /* TRIAL68 advance: gap 57 ticks at measured 17 ticks/slot
     * (tick supply below nominal) resumes 3 slots ahead, near
     * the playhead, instead of repeating ~0.93s.  Nominal
     * 19.5 ticks/slot also rounds to 3.  Cap is ring-1. */
    CHECK(ra_resync_advance_slots(57, 17u * 16u, 3) == 3);
    CHECK(ra_resync_advance_slots(57, 312u, 3) == 3);
    CHECK(ra_resync_advance_slots(57, 28u * 16u, 3) == 2);
    CHECK(ra_resync_advance_slots(200, 17u * 16u, 3) == 3);
    CHECK(ra_resync_advance_slots(57, 0, 3) == 0);
    CHECK(ra_resync_advance_slots(57, 17u * 16u, 0) == 0);
    CHECK(ra_resync_advance_slots(0, 17u * 16u, 3) == 0);
    /* Refill-ahead guard: at nominal 19.5 ticks/slot, no
     * refill is allowed before the first boundary, one after
     * it, and an extra hit a few ticks later still allows
     * only one (the false hit cannot lap the playhead). */
    CHECK(ra_refill_allowed_slots(0, 312u) == 0);
    CHECK(ra_refill_allowed_slots(19, 312u) == 0);
    CHECK(ra_refill_allowed_slots(20, 312u) == 1);
    CHECK(ra_refill_allowed_slots(25, 312u) == 1);
    CHECK(ra_refill_allowed_slots(39, 312u) == 2);
    /* Fast tick (57 ticks/slot measured): one refill per
     * measured interval, no nominal-rate overrun. */
    CHECK(ra_refill_allowed_slots(56, 57u * 16u) == 0);
    CHECK(ra_refill_allowed_slots(57, 57u * 16u) == 1);
    CHECK(ra_refill_allowed_slots(114, 57u * 16u) == 2);
    /* Slow tick (12 ticks/slot): allowance follows. */
    CHECK(ra_refill_allowed_slots(12, 12u * 16u) == 1);
    CHECK(ra_refill_allowed_slots(120, 12u * 16u) == 10);
    CHECK(ra_refill_allowed_slots(120, 0) == 0xffffffffu);

    /* Sensor-voice LSAX mapping: 64 slots of 128 bytes.
     * Slot starts map to their index, mid-slot readbacks
     * floor to the entered slot, and anything outside the
     * sample is rejected so the caller can fall back. */
    CHECK(ra_sensor_slot_index(0x46000, 0x46000, 128, 64) == 0);
    CHECK(ra_sensor_slot_index(0x46080, 0x46000, 128, 64) == 1);
    CHECK(ra_sensor_slot_index(0x460ff, 0x46000, 128, 64) == 1);
    CHECK(ra_sensor_slot_index(0x46000 + 63 * 128, 0x46000,
                               128, 64) == 63);
    CHECK(ra_sensor_slot_index(0x46000 + 64 * 128, 0x46000,
                               128, 64) == -1);
    CHECK(ra_sensor_slot_index(0x45fff, 0x46000, 128, 64) == -1);
    CHECK(ra_sensor_slot_index(0x46000, 0x46000, 0, 64) == -1);
    CHECK(ra_sensor_slot_index(0x46000, 0x46000, 128, 0) == -1);

    /* Sensor wrap fold: polls stalled past the 64-slot
     * sample end (end+repeat) wrap LSAX to a small index;
     * an index below the previous one folds one whole
     * sample into the base so the completed bound never
     * regresses.  Normal advance, no movement, the re-key
     * threshold crossing (the caller resets its index on
     * re-key, so that path never looks like a wrap) and
     * invalid readbacks fold nothing. */
    CHECK(ra_sensor_wrap_fold(59, 2, 64) == 64);
    CHECK(ra_sensor_wrap_fold(59, 0, 64) == 64);
    CHECK(ra_sensor_wrap_fold(1, 0, 64) == 64);
    CHECK(ra_sensor_wrap_fold(59, 59, 64) == 0);
    CHECK(ra_sensor_wrap_fold(0, 0, 64) == 0);
    CHECK(ra_sensor_wrap_fold(10, 20, 64) == 0);
    CHECK(ra_sensor_wrap_fold(59, 60, 64) == 0);
    CHECK(ra_sensor_wrap_fold(59, 63, 64) == 0);
    CHECK(ra_sensor_wrap_fold(59, -1, 64) == 0);
    CHECK(ra_sensor_wrap_fold(59, 2, 0) == 0);
    CHECK(ra_sensor_wrap_fold(64, 2, 64) == 0);
    CHECK(ra_sensor_wrap_fold(59, 64, 64) == 0);
    /* Completed bound across a wrap, composed the way the
     * caller composes it (base + fold + index): monotonic
     * where the naive base + index regressed by 57. */
    CHECK(100 + ra_sensor_wrap_fold(59, 2, 64) + 2 == 166);
    CHECK(100 + ra_sensor_wrap_fold(59, 59, 64) + 59 == 159);

    /* TRIAL69 rate-invariant evidence. */
    {
        struct ra_desync d;
        /* Healthy nominal cadence never suspects. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_hit(&d, 20, 2) == RA_DESYNC_NONE);
        CHECK(ra_desync_on_gap(&d, 40, 2) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_NORMAL);
        /* Fast tick (3x): first long interval only suspects,
         * second similar long interval adapts the estimate
         * and cancels -- no re-sync, no skip. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_hit(&d, 58, 2) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_CONFIRM);
        CHECK(ra_desync_on_hit(&d, 59, 3) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_NORMAL);
        CHECK((d.interval_x16 >> 4) >= 58u);
        CHECK(ra_desync_on_gap(&d, 58, 3) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_NORMAL);
        /* Polling stop: long interval, then nominal cadence
         * confirms collapsed boundaries -> re-sync. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_hit(&d, 200, 2) == RA_DESYNC_NONE);
        CHECK(ra_desync_on_hit(&d, 20, 3) == RA_DESYNC_RESYNC);
        CHECK(d.suspect_interval == 200u);
        /* Polling stop with ring-lap cadence after (8-slot
         * ring: 156 ticks) must not masquerade as a rate
         * change. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_gap(&d, 58, 5) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_SUSPECT);
        CHECK(ra_desync_on_hit(&d, 100, 6) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_CONFIRM);
        CHECK(ra_desync_on_hit(&d, 156, 7) == RA_DESYNC_RESYNC);
        /* No hit at all past threshold + window re-syncs. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_gap(&d, 58, 5) == RA_DESYNC_NONE);
        CHECK(ra_desync_on_gap(&d, 100, 5) == RA_DESYNC_NONE);
        CHECK(ra_desync_on_gap(&d, 200, 5) == RA_DESYNC_RESYNC);
        /* Slow tick supply (interval below nominal) is
         * healthy and pulls the estimate down. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_hit(&d, 12, 2) == RA_DESYNC_NONE);
        CHECK(ra_desync_on_hit(&d, 12, 3) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_NORMAL);
        /* No hits yet is the watchdog case, never suspect. */
        ra_desync_init(&d, 312u);
        CHECK(ra_desync_on_gap(&d, 10000, 0) == RA_DESYNC_NONE);
        CHECK(d.state == RA_DESYNC_NORMAL);
    }
}

int main(void)
{
    test_spu();
    test_cue();
    test_toggle();
    test_config_flags();
    test_sched();
    test_desync();
    test_tick_stream();
    test_refine();
    if (failures) {
        printf("%d failures\n", failures);
        return 1;
    }
    printf("route_a_poc host tests OK\n");
    return 0;
}
