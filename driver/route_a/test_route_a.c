#include "srwf_route_a.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Fake SPU ring: 2 channels x 64 blocks.  Block i of the source is
 * filled with byte i (flag byte 0) so the played sequence is readable. */
#define RING_BLOCKS 64
#define SLOT_BLOCKS 16
static uint8_t ring[2][RING_BLOCKS * 16];
static unsigned key_ons, key_offs;
static uint16_t last_volume;

static int write_fail_next;
static int spu_write(void *ctx, unsigned ch, uint32_t off,
                     const uint8_t *data, uint32_t bytes)
{
    (void)ctx;
    if (write_fail_next) { write_fail_next = 0; return -1; }
    assert(ch < 2 && off + bytes <= sizeof ring[0]);
    memcpy(ring[ch] + off, data, bytes);
    return 0;
}
static void key_on(void *ctx, uint16_t pitch)
{ (void)ctx; assert(pitch == 0x1000); key_ons++; }
static void key_off(void *ctx) { (void)ctx; key_offs++; }
static void set_volume(void *ctx, uint16_t l, uint16_t r)
{ (void)ctx; assert(l == r); last_volume = l; }

static uint8_t src_l[256 * 16], src_r[256 * 16];

int main(void)
{
    struct sra_player p;
    struct sra_track track;
    struct sra_io io = {0, spu_write, key_on, key_off, set_volume};
    uint32_t gen, i;
    int slot;

    for (i = 0; i < 256; i++) {
        memset(src_l + i * 16, (int)i, 16);
        memset(src_r + i * 16, (int)(255 - i), 16);
        src_l[i * 16 + 1] = 0;
        src_r[i * 16 + 1] = 0;
    }
    /* intro 32 blocks, loop 64 blocks, total 96. */
    memset(&track, 0, sizeof track);
    track.left = src_l; track.right = src_r;
    track.intro_blocks = 32; track.total_blocks = 96; track.pitch = 0x1000;

    sra_init(&p, RING_BLOCKS, SLOT_BLOCKS);
    assert(sra_start(&p, &track, 96, io, &gen) == SRA_OK);
    assert(key_ons == 1 && last_volume == 0x3fff);
    /* Prefill: ring holds source blocks 0..63.  Only the ring's
     * first block carries a loop-start flag (repeat address =
     * ring start); only the last block is end+repeat.  Per-slot
     * loop-start flags would move the repeat address to the
     * last slot (TRIAL03 defect). */
    assert(ring[0][0] == 0 && ring[0][1] == 4);
    assert(ring[0][16 * 16 + 1] == 0);
    assert(ring[0][32 * 16 + 1] == 0);
    assert(ring[0][48 * 16 + 1] == 0);
    assert(ring[0][17] == 0 && ring[0][63 * 16 + 1] == 3);
    assert(ring[0][63 * 16] == 63);
    assert(ring[1][16] == 254 && ring[1][17] == 0);
    assert(ring[1][16 * 16 + 1] == 0 && ring[1][63 * 16 + 1] == 3);
    assert(ring[1][1] == 4);

    /* Play 8 slots: copies advance 64..127, wrapping 96 -> 32. */
    for (slot = 0; slot < 8; slot++)
        assert(sra_on_slot_done(&p, gen) == SRA_OK);
    assert(p.abs_played == 128 && p.underruns == 0);
    /* Last refilled slot is slot 3 (blocks 48..63 of ring) holding
     * absolute blocks 176..191 -> source 32+(176-96)%64=48..63. */
    assert(ring[0][48 * 16] == 48);
    assert(ring[0][63 * 16] == 63 && ring[0][63 * 16 + 1] == 3);
    /* Slot 0 was refilled at absolute 128..143 -> source 64..79,
     * with loop-start flag patched on its first block. */
    assert(ring[0][0] == 64 && ring[0][1] == 4);

    /* Stale generation is rejected. */
    assert(sra_on_slot_done(&p, gen + 1) == SRA_STALE);
    assert(sra_pause(&p, gen + 1) == SRA_STALE);

    /* Pause/resume restarts copying at the played position. */
    assert(sra_pause(&p, gen) == SRA_OK && key_offs == 1);
    assert(sra_on_slot_done(&p, gen) == SRA_OK && p.abs_played == 128);
    assert(sra_resume(&p, gen) == SRA_OK && key_ons == 2);
    /* Ring refilled from absolute 128: source 64..127 wrapping to 32. */
    assert(ring[0][0] == 64 && ring[0][1] == 4);
    assert(ring[0][32 * 16] == 32); /* absolute 160 -> source 32 */
    assert(sra_stop(&p, gen) == SRA_OK && key_offs == 2);

    /* Head start with slow loader: underrun inserts silence, source
     * does not advance, playback recovers when loading completes. */
    sra_init(&p, RING_BLOCKS, SLOT_BLOCKS);
    assert(sra_start(&p, &track, 40, io, &gen) == SRA_OK);
    assert(p.underruns > 0); /* prefill already outran the 40 loaded */
    assert(sra_set_loaded(&p, gen, 96) == SRA_OK);
    assert(sra_set_loaded(&p, gen, 50) == SRA_INVALID); /* no rewind */
    for (slot = 0; slot < 4; slot++)
        assert(sra_on_slot_done(&p, gen) == SRA_OK);
    assert(sra_stop(&p, gen) == SRA_OK);

    /* Deferred ring write: source position must not advance and
     * the same slot is retried, so a busy native transfer cannot
     * leave stale content to be replayed (TRIAL06). */
    track.total_blocks = 96;
    sra_init(&p, RING_BLOCKS, SLOT_BLOCKS);
    assert(sra_start(&p, &track, 96, io, &gen) == SRA_OK);
    {
        uint64_t copied = p.abs_copied;
        unsigned next = p.next_slot;
        write_fail_next = 1; /* first channel write refused */
        assert(sra_on_slot_done(&p, gen) == SRA_DEFERRED);
        assert(p.abs_copied == copied && p.next_slot == next);
        assert(sra_on_slot_done(&p, gen) == SRA_OK); /* retry */
        assert(p.abs_copied == copied + SLOT_BLOCKS);
    }
    assert(sra_stop(&p, gen) == SRA_OK);

    /* Invalid geometry rejected. */
    track.total_blocks = 32;
    assert(sra_start(&p, &track, 32, io, &gen) == SRA_INVALID);

    printf("route_a ring model: wrap/flags/underrun/pause/stale ok\n");
    return 0;
}
