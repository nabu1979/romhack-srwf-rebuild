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
}

static void test_poll(void)
{
    struct ra_ring_poll p;
    int rw = -1;
    unsigned total = 0;
    /* 4 slots.  Normal lap: enter 1,2,3 (rewrite at 3), LSAX
     * reads 0 during last slot and slot 0 (ignored), enter 1
     * confirms the lap and completes slots 3 and 0. */
    ra_ring_poll_init(&p);
    CHECK(ra_ring_poll_update(&p, 0, 4, &rw) == 0 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 1, 4, &rw) == 1 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 1, 4, &rw) == 0);
    CHECK(ra_ring_poll_update(&p, 2, 4, &rw) == 1 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 3, 4, &rw) == 1 && rw == 1);
    CHECK(ra_ring_poll_update(&p, 0, 4, &rw) == 0 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 0, 4, &rw) == 0);
    CHECK(ra_ring_poll_update(&p, 1, 4, &rw) == 2 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 2, 4, &rw) == 1);
    CHECK(ra_ring_poll_update(&p, 3, 4, &rw) == 1 && rw == 1);
    CHECK(ra_ring_poll_update(&p, 1, 4, &rw) == 2);

    /* Tick stall skipping entries: 0 -> 3 refills slots 0,1,2
     * and still rewrites LSAX; lap confirmed at entered 2
     * refills 3,0,1. */
    ra_ring_poll_init(&p);
    CHECK(ra_ring_poll_update(&p, 3, 4, &rw) == 3 && rw == 1);
    CHECK(ra_ring_poll_update(&p, 0, 4, &rw) == 0);
    CHECK(ra_ring_poll_update(&p, 2, 4, &rw) == 3 && rw == 0);
    CHECK(ra_ring_poll_update(&p, 3, 4, &rw) == 1 && rw == 1);

    /* Long-run accounting: 40 laps of single-step entries refill
     * 4 slots per lap with no drift or double-count; the final
     * lap's last-slot+slot0 pair is counted at the next lap's
     * entered==1, hence 159 here. */
    ra_ring_poll_init(&p);
    {
        unsigned lap, entered;
        for (lap = 0; lap < 40; lap++) {
            for (entered = 1; entered < 4; entered++)
                total += ra_ring_poll_update(&p, entered, 4, &rw);
            total += ra_ring_poll_update(&p, 0, 4, &rw);
        }
    }
    CHECK(total == 40 * 4 - 1);

    /* Invalid entered is ignored. */
    CHECK(ra_ring_poll_update(&p, 4, 4, &rw) == 0);
}

/* Model pause refinement with a recording io. */
static uint8_t chan_l[64 * 16], chan_r[64 * 16];
static void rec_write(void *ctx, unsigned ch, uint32_t off,
                      const uint8_t *data, uint32_t bytes)
{
    (void)ctx; (void)ch; (void)off; (void)data; (void)bytes;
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
    t.intro_blocks = 8; t.total_blocks = 64; t.pitch = 0x1000;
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
    /* Default SS: matched cue streams, unmatched (incl. native-only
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
    /* Native-default build: OFF from boot. */
    ra_toggle_init(&t, 0);
    CHECK(t.ss_enabled == 0 && ra_toggle_route_ss(&t, 1) == 0);
    /* Any nonzero value normalizes to ON. */
    CHECK(ra_toggle_set(&t, 7) == 1 && t.ss_enabled == 1);
}

static void test_override(void)
{
    struct ra_source_toggle g;
    struct ra_source_override o;
    ra_toggle_init(&g, 0); /* global: original */
    ra_override_init(&o);
    /* Inactive: global decides; stray set cannot arm it. */
    CHECK(ra_route_ss_effective(&g, &o, 1) == 0);
    CHECK(ra_override_set(&o, 1) == 0 && o.active == 0);
    /* Enter inherits global OFF; flip inside wins over global
     * without modifying it.  Unmatched cue stays native. */
    ra_override_enter(&o, g.ss_enabled);
    CHECK(o.active == 1 && o.ss_enabled == 0 && o.enters == 1);
    CHECK(ra_override_set(&o, 1) == 1);
    CHECK(ra_route_ss_effective(&g, &o, 1) == 1);
    CHECK(ra_route_ss_effective(&g, &o, 0) == 0);
    CHECK(g.ss_enabled == 0);
    /* Exit discards: back to global.  Re-enter re-inherits the
     * global value, not the previous audition choice. */
    ra_override_exit(&o);
    CHECK(o.active == 0);
    CHECK(ra_route_ss_effective(&g, &o, 1) == 0);
    ra_override_enter(&o, g.ss_enabled);
    CHECK(o.ss_enabled == 0 && o.enters == 2);
    /* Global flipped while inside (options unreachable in
     * practice): override still wins until exit. */
    ra_toggle_set(&g, 1);
    CHECK(ra_route_ss_effective(&g, &o, 1) == 0);
    ra_override_exit(&o);
    CHECK(ra_route_ss_effective(&g, &o, 1) == 1);
    /* Enter with global SS inherits SS. */
    ra_override_enter(&o, g.ss_enabled);
    CHECK(o.ss_enabled == 1);
    CHECK(ra_override_set(&o, 0) == 1);
    CHECK(ra_route_ss_effective(&g, &o, 1) == 0);
    CHECK(g.ss_enabled == 1);
}


/* Full LSAX-sensed streaming simulation at real geometry
 * (ring 2048 blocks, slot 512, tick every 26 blocks ~735 samples
 * at 44.1kHz): a fake playhead walks the ring block by block,
 * hardware copies slot-start addresses into LSAX, the end+repeat
 * block jumps to LSAX, and ticks poll LSAX and refill.  The
 * played source sequence must stay continuous across ring laps
 * and the intro->loop wrap.  This is the TRIAL02 failure mode:
 * polling ENVX instead of LSAX refilled nothing and the first
 * ring lap (2048 blocks = 1.30s at 44.1kHz) repeated. */
static uint8_t sim_ring[2][2048 * 16];
static void sim_write(void *ctx, unsigned ch, uint32_t off,
                      const uint8_t *data, uint32_t bytes)
{
    (void)ctx;
    memcpy(sim_ring[ch] + off, data, bytes);
}
static void test_lsax_stream(void)
{
    struct sra_player p;
    struct sra_track t;
    struct sra_io io;
    struct ra_ring_poll poll;
    uint32_t gen = 0, abs_block;
    unsigned pos = 0;       /* playhead block in ring */
    unsigned lsax = 0;      /* LSAX as block offset in ring */
    static uint8_t l[5000 * 16], r[5000 * 16];
    unsigned i;
    for (i = 0; i < 5000; i++) {
        memset(l + i * 16, 0, 16);
        memset(r + i * 16, 0, 16);
        l[i * 16 + 2] = r[i * 16 + 2] = (uint8_t)i;
        l[i * 16 + 3] = r[i * 16 + 3] = (uint8_t)(i >> 8);
    }
    t.left = l; t.right = r;
    t.intro_blocks = 1000; t.total_blocks = 5000; t.pitch = 0x1000;
    io.context = 0; io.spu_write = sim_write; io.key_on = rec_key;
    io.key_off = rec_off; io.set_volume = rec_vol;
    sra_init(&p, 2048, 512);
    CHECK(sra_start(&p, &t, 5000, io, &gen) == SRA_OK);
    ra_ring_poll_init(&poll);
    for (abs_block = 0; abs_block < 30000; abs_block++) {
        unsigned expect = abs_block < 5000
                              ? abs_block
                              : 1000 + (abs_block - 5000) % 4000;
        unsigned got_l = sim_ring[0][pos * 16 + 2] |
                         (sim_ring[0][pos * 16 + 3] << 8);
        unsigned got_r = sim_ring[1][pos * 16 + 2] |
                         (sim_ring[1][pos * 16 + 3] << 8);
        int rw = 0;
        unsigned refills, k;
        /* Hardware: loop-start flag copies block addr to LSAX. */
        if (sim_ring[0][pos * 16 + 1] & 4) lsax = pos;
        if (got_l != expect || got_r != expect) {
            printf("FAIL lsax stream abs %u pos %u got %u/%u "
                   "expect %u\n", abs_block, pos, got_l, got_r, expect);
            failures++;
            break;
        }
        /* Advance; end+repeat jumps to LSAX. */
        if (sim_ring[0][pos * 16 + 1] & 1)
            pos = lsax;
        else
            pos = (pos + 1) % 2048;
        /* Tick every 26 blocks: poll LSAX, refill, rewrite. */
        if (abs_block % 26 == 25) {
            refills = ra_ring_poll_update(&poll, lsax / 512, 4, &rw);
            if (rw) lsax = 0;
            for (k = 0; k < refills; k++)
                CHECK(sra_on_slot_done(&p, gen) == SRA_OK);
        }
    }
    CHECK(p.underruns == 0);
    CHECK(sra_stop(&p, gen) == SRA_OK);
}

int main(void)
{
    test_spu();
    test_cue();
    test_toggle();
    test_override();
    test_poll();
    test_lsax_stream();
    test_refine();
    if (failures) {
        printf("%d failures\n", failures);
        return 1;
    }
    printf("route_a_poc host tests OK\n");
    return 0;
}
