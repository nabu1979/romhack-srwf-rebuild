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
    CHECK(fake_spu[0x144] == 0);            /* KON lo untouched */
    CHECK(fake_spu[0x145] == 0xc0);         /* KON hi bits 6,7 */
    ra_spu_key_off(&s, 1u << 22);
    CHECK(fake_spu[0x147] == 0x40);         /* KOF hi bit 6 */

    fake_spu[0x148] = 0xffff; fake_spu[0x149] = 0xff;
    fake_spu[0x14a] = 0xffff; fake_spu[0x14b] = 0xff;
    fake_spu[0x14c] = 0xffff; fake_spu[0x14d] = 0xff;
    ra_spu_clear_masks(&s, (1u << 22) | (1u << 23));
    CHECK(fake_spu[0x148] == 0xffff && fake_spu[0x149] == 0x3f);
    CHECK(fake_spu[0x14b] == 0x3f && fake_spu[0x14d] == 0x3f);

    fake_spu[22 * 8 + 6] = (uint16_t)(0x61230 / 8);
    CHECK(ra_spu_current_addr(&s, 22) == 0x61230);

    /* CPU write: SPUCNT mode set then restored, data streamed. */
    fake_spu[0x155] = 0x8000; /* SPU enable, mode 0 */
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == 0);
    CHECK(fake_spu[0x153] == 0x60000 / 8);
    CHECK(fake_spu[0x155] == 0x8000);
    CHECK(fake_spu[0x154] == (uint16_t)(data[126] | (data[127] << 8)));

    /* Native DMA busy: defer without writing. */
    fake_dma[2] = 0x01000000u;
    fake_spu[0x154] = 0xbeef;
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == -1);
    CHECK(fake_spu[0x154] == 0xbeef);
    CHECK(s.busy_defers == 1);
    fake_dma[2] = 0;

    /* DMA path with a stuck CHCR: timeout, abort, CPU fallback. */
    s.use_dma = 1;
    CHECK(ra_spu_write(&s, 0x60000, data, sizeof data, 0) == 0);
    CHECK(s.dma_timeouts == 1);
    CHECK(fake_dma[2] == 0); /* aborted */
    CHECK(fake_dma[1] == ((128u / 64u) << 16 | 16u));
    CHECK(fake_spu[0x155] == 0x8000);
    CHECK(fake_spu[0x154] == (uint16_t)(data[126] | (data[127] << 8)));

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
    uint32_t last = 0, carry = 0;
    /* ring 2048 blocks, slot 512. */
    CHECK(ra_poll_slots(100, &last, &carry, 2048, 512) == 0);
    CHECK(carry == 100);
    CHECK(ra_poll_slots(600, &last, &carry, 2048, 512) == 1);
    CHECK(carry == 88);
    /* Wrap past ring end: 600 -> 100 is 1548 blocks. */
    CHECK(ra_poll_slots(100, &last, &carry, 2048, 512) == 3);
    CHECK(carry == 88 + 1548 - 3 * 512);
    CHECK(ra_poll_offset_in_slot(600, 1, 2048, 512) == 88);
    CHECK(ra_poll_offset_in_slot(100, 1, 2048, 512) == 512);
    CHECK(ra_poll_offset_in_slot(10, 0, 2048, 512) == 10);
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

int main(void)
{
    test_spu();
    test_cue();
    test_toggle();
    test_override();
    test_poll();
    test_refine();
    if (failures) {
        printf("%d failures\n", failures);
        return 1;
    }
    printf("route_a_poc host tests OK\n");
    return 0;
}
