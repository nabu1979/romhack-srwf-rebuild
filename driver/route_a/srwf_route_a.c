#include "srwf_route_a.h"

/* Freestanding: no libc string.h (MIPS target has no headers here). */
static void bytes_copy(uint8_t *dst, const uint8_t *src, uint32_t n)
{
    uint32_t i;
    for (i = 0; i < n; i++) dst[i] = src[i];
}
static void bytes_zero(uint8_t *dst, uint32_t n)
{
    uint32_t i;
    for (i = 0; i < n; i++) dst[i] = 0;
}

#define BLOCK_BYTES 16u
/* Filter 0, shift 0, all-zero nibbles: decays predictor history to 0. */
static const uint8_t SILENCE[BLOCK_BYTES] = {0};

void sra_init(struct sra_player *p, uint32_t ring_blocks, uint32_t slot_blocks)
{
    if (!p) return;
    bytes_zero((uint8_t *)p, sizeof *p);
    p->ring_blocks = ring_blocks;
    p->slot_blocks = slot_blocks;
    p->volume = 0x3fff;
}

static uint32_t loop_blocks(const struct sra_player *p)
{
    return p->track.total_blocks - p->track.intro_blocks;
}

static uint32_t src_index(const struct sra_player *p, uint64_t abs_block)
{
    if (abs_block < p->track.total_blocks) return (uint32_t)abs_block;
    return p->track.intro_blocks +
           (uint32_t)((abs_block - p->track.total_blocks) % loop_blocks(p));
}

static int block_available(const struct sra_player *p, uint64_t abs_block)
{
    if (p->loaded_blocks >= p->track.total_blocks) return 1;
    return abs_block < p->loaded_blocks;
}

/* Copy one slot (both channels) from cache into the ring.  The caller
 * provides scratch of slot_blocks*BLOCK_BYTES; on target this is the
 * DMA staging buffer in expanded RAM.  Here a static cap keeps the
 * host model allocation-free: slot_blocks must be <= 1024. */
static uint8_t scratch[1024 * BLOCK_BYTES];

static int fill_slot(struct sra_player *p, uint32_t slot)
{
    unsigned ch;
    int write_failed = 0;
    uint32_t j;
    for (ch = 0; ch < 2; ch++) {
        const uint8_t *src = ch ? p->track.right : p->track.left;
        int underran = 0;
        for (j = 0; j < p->slot_blocks; j++) {
            uint64_t abs_block = p->abs_copied + j;
            uint32_t pos = slot * p->slot_blocks + j;
            uint8_t *dst = scratch + j * BLOCK_BYTES;
            if (block_available(p, abs_block)) {
                uint32_t idx = src_index(p, abs_block);
                const uint8_t *block;
                if (p->track.layout == 1) {
                    /* Interleaved slot pairs: slot s holds L then R. */
                    uint32_t s = idx / p->slot_blocks;
                    uint32_t within = idx % p->slot_blocks;
                    block = p->track.left +
                        ((s * 2u + ch) * p->slot_blocks + within) *
                            BLOCK_BYTES;
                } else {
                    block = src + idx * BLOCK_BYTES;
                }
                bytes_copy(dst, block, BLOCK_BYTES);
            } else {
                bytes_copy(dst, SILENCE, BLOCK_BYTES);
                underran = 1;
            }
            /* Loop-start flag only on the ring's first block, so
             * the repeat address always names the ring start and
             * the end+repeat jump on the last block wraps the
             * whole ring.  Per-slot loop-start flags (TRIAL03)
             * would move the repeat address to the last slot,
             * and rewriting LSAX to fix that latches it against
             * further loop-start updates until key-on (PSXSPX;
             * DuckStation ignore_loop_address), which blinded
             * slot-entry sensing after one lap.  Refill timing
             * comes from the tick scheduler instead. */
            dst[1] = (uint8_t)((pos == 0 ? 4 : 0) |
                               (pos == p->ring_blocks - 1 ? 3 : 0));
        }
        if (underran && ch == 0) p->underruns++;
        if (p->io.spu_write(p->io.context, ch,
                            slot * p->slot_blocks * BLOCK_BYTES,
                            scratch, p->slot_blocks * BLOCK_BYTES) != 0)
            write_failed = 1;
    }
    /* Advance only over blocks that were actually available; silence
     * inserted for unloaded cache does not consume source.  If the
     * slot straddled the loaded frontier, the unavailable tail will
     * be retried on the next slot, so playback slips by whole slots
     * in the worst case rather than skipping source. */
    if (write_failed) return -1; /* source does not advance */
    {
        uint32_t advance = 0;
        while (advance < p->slot_blocks &&
               block_available(p, p->abs_copied + advance))
            advance++;
        p->abs_copied += advance;
        if (advance < p->slot_blocks && advance > 0) {
            /* Partial slot: the copied prefix will play, then silence,
             * then the retried tail.  Counted as underrun above. */
        }
    }
    return 0;
}

static int valid_config(const struct sra_player *p)
{
    return p->ring_blocks && p->slot_blocks &&
           p->ring_blocks % p->slot_blocks == 0 &&
           p->ring_blocks / p->slot_blocks >= 2 &&
           p->slot_blocks <= 1024;
}

int sra_start(struct sra_player *p, const struct sra_track *track,
              uint32_t loaded_blocks, struct sra_io io, uint32_t *generation)
{
    uint32_t slot, nslots;
    if (!p || !track || !generation || !valid_config(p) ||
        !track->left || (track->layout == 0 && !track->right) ||
        track->layout > 1 || !io.spu_write || !io.key_on ||
        !io.key_off || !io.set_volume ||
        track->total_blocks <= track->intro_blocks ||
        loaded_blocks > track->total_blocks ||
        p->generation == UINT32_MAX)
        return SRA_INVALID;
    if (p->playing) p->io.key_off(p->io.context);
    p->track = *track;
    p->io = io;
    p->generation++;
    p->loaded_blocks = loaded_blocks;
    p->abs_copied = 0;
    p->abs_played = 0;
    p->next_slot = 0;
    p->underruns = 0;
    p->playing = 1;
    p->paused = 0;
    nslots = p->ring_blocks / p->slot_blocks;
    for (slot = 0; slot < nslots; slot++)
        if (fill_slot(p, slot) != 0) { p->playing = 0; return SRA_DEFERRED; }
    p->io.set_volume(p->io.context, p->volume, p->volume);
    p->io.key_on(p->io.context, p->track.pitch);
    *generation = p->generation;
    return SRA_OK;
}

int sra_set_loaded(struct sra_player *p, uint32_t generation,
                   uint32_t loaded_blocks)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (loaded_blocks < p->loaded_blocks ||
        loaded_blocks > p->track.total_blocks)
        return SRA_INVALID;
    p->loaded_blocks = loaded_blocks;
    return SRA_OK;
}

int sra_on_slot_done(struct sra_player *p, uint32_t generation)
{
    uint32_t nslots;
    if (!p || p->generation != generation) return SRA_STALE;
    if (!p->playing || p->paused) return SRA_OK;
    nslots = p->ring_blocks / p->slot_blocks;
    if (fill_slot(p, p->next_slot) != 0) return SRA_DEFERRED;
    p->abs_played += p->slot_blocks;
    p->next_slot = (p->next_slot + 1) % nslots;
    return SRA_OK;
}

int sra_pause(struct sra_player *p, uint32_t generation)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (p->playing && !p->paused) {
        p->io.key_off(p->io.context);
        p->paused = 1;
    }
    return SRA_OK;
}

int sra_refine_played(struct sra_player *p, uint32_t generation,
                      uint64_t abs_blocks)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (!p->playing || p->paused) return SRA_OK;
    if (abs_blocks < p->abs_played ||
        abs_blocks > p->abs_played + p->slot_blocks)
        return SRA_INVALID;
    p->abs_played = abs_blocks;
    return SRA_OK;
}

int sra_advance_played(struct sra_player *p, uint32_t generation,
                       uint32_t blocks)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (!p->playing) return SRA_OK;
    if ((uint64_t)blocks > p->abs_copied - p->abs_played)
        return SRA_INVALID;
    p->abs_played += blocks;
    return SRA_OK;
}

int sra_resume(struct sra_player *p, uint32_t generation)
{
    uint32_t slot, nslots;
    if (!p || p->generation != generation) return SRA_STALE;
    if (!p->playing || !p->paused) return SRA_OK;
    /* Discard ring contents; restart copying at the played position.
     * Granularity is one slot (see header). */
    p->abs_copied = p->abs_played;
    p->next_slot = 0;
    nslots = p->ring_blocks / p->slot_blocks;
    for (slot = 0; slot < nslots; slot++)
        if (fill_slot(p, slot) != 0) return SRA_DEFERRED;
    p->paused = 0;
    p->io.key_on(p->io.context, p->track.pitch);
    return SRA_OK;
}

int sra_stop(struct sra_player *p, uint32_t generation)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (p->playing) {
        p->io.key_off(p->io.context);
        p->playing = 0;
        p->paused = 0;
    }
    return SRA_OK;
}

int sra_set_volume(struct sra_player *p, uint32_t generation, uint16_t volume)
{
    if (!p || p->generation != generation) return SRA_STALE;
    if (volume > 0x3fff) return SRA_INVALID;
    p->volume = volume;
    if (p->playing)
        p->io.set_volume(p->io.context, volume, volume);
    return SRA_OK;
}
