#include "route_a_cd.h"

/* Freestanding: no libc string.h (MIPS target has no headers here). */
static void bytes_zero(uint8_t *dst, uint32_t n)
{
    uint32_t i;
    for (i = 0; i < n; i++) dst[i] = 0;
}

#define SECTOR_BYTES 2048u
#define BLOCK_BYTES 16u
/* 10s at the nominal 60Hz tick: a chunk is ~53ms of transfer, so
 * this only fires on a genuinely stuck read. */
#define DEFAULT_TIMEOUT_TICKS 600u

void ra_cd_init(struct ra_cd_loader *l)
{
    if (!l) return;
    bytes_zero((uint8_t *)l, sizeof *l);
    l->state = RA_CD_IDLE;
    l->timeout_ticks = DEFAULT_TIMEOUT_TICKS;
}

static uint32_t slot_pair_sectors(const struct ra_cd_loader *l)
{
    return 2u * l->slot_blocks * BLOCK_BYTES / SECTOR_BYTES;
}

static int begin_common(struct ra_cd_loader *l, uint32_t file_lba,
                        uint32_t file_sectors, uint32_t total_blocks,
                        uint32_t slot_blocks, uint32_t head_slots,
                        uint32_t chunk_slots, uint8_t *cache,
                        uint8_t *head_dst, int head_only)
{
    uint32_t slots_total;
    if (!l || !cache || !slot_blocks || !chunk_slots || !total_blocks)
        return -1;
    if (head_dst && head_slots % chunk_slots)
        return -1; /* a chunk would straddle head/cache */
    if ((2u * slot_blocks * BLOCK_BYTES) % SECTOR_BYTES)
        return -1;
    slots_total = (total_blocks + slot_blocks - 1u) / slot_blocks;
    if (file_sectors != 1u + slots_total *
            (2u * slot_blocks * BLOCK_BYTES / SECTOR_BYTES))
        return -1;
    if (head_slots > slots_total) head_slots = slots_total;
    l->state = RA_CD_HEADER;
    l->head_reported = 0;
    l->in_flight = 0;
    l->file_lba = file_lba;
    l->file_sectors = file_sectors;
    l->total_blocks = total_blocks;
    l->slot_blocks = slot_blocks;
    l->slots_total = slots_total;
    l->slots_loaded = 0;
    l->head_slots = head_slots;
    l->chunk_slots = chunk_slots;
    l->flight_slots = 0;
    l->flight_ticks = 0;
    l->cache = cache;
    l->head_dst = head_dst;
    l->head_only = head_only ? 1u : 0u;
    l->hold_issue = 0;
    l->chunks_issued = 0;
    l->yields = 0;
    l->errors = 0;
    return 0;
}

int ra_cd_begin(struct ra_cd_loader *l, uint32_t file_lba,
                uint32_t file_sectors, uint32_t total_blocks,
                uint32_t slot_blocks, uint32_t head_slots,
                uint32_t chunk_slots, uint8_t *cache)
{
    return begin_common(l, file_lba, file_sectors, total_blocks,
                        slot_blocks, head_slots, chunk_slots, cache,
                        0, 0);
}

int ra_cd_begin_prefetch(struct ra_cd_loader *l, uint32_t file_lba,
                         uint32_t file_sectors, uint32_t total_blocks,
                         uint32_t slot_blocks, uint32_t head_slots,
                         uint32_t chunk_slots, uint8_t *cache,
                         uint8_t *head_dst)
{
    if (!head_dst) return -1;
    return begin_common(l, file_lba, file_sectors, total_blocks,
                        slot_blocks, head_slots, chunk_slots, cache,
                        head_dst, 1);
}

void ra_cd_adopt(struct ra_cd_loader *l)
{
    if (l) l->head_only = 0;
}

uint32_t ra_cd_loaded_blocks(const struct ra_cd_loader *l)
{
    uint32_t blocks = l->slots_loaded * l->slot_blocks;
    return blocks > l->total_blocks ? l->total_blocks : blocks;
}

static uint32_t rd32le(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* RAS2 header: magic, rate, pitch, intro, loop, total, intro_end,
 * loop_end, channel_bytes, slot_blocks, file_sectors.  The config
 * values (total, slot, file sectors) must match the disc file;
 * rate/pitch/intro are the caller's config and are not rechecked
 * here beyond sanity. */
static int header_valid(const struct ra_cd_loader *l)
{
    const uint8_t *h = l->header;
    if (h[0] != 'R' || h[1] != 'A' || h[2] != 'S' || h[3] != '2')
        return 0;
    if (rd32le(h + 20) != l->total_blocks) return 0;
    if (rd32le(h + 36) != l->slot_blocks) return 0;
    if (rd32le(h + 40) != l->file_sectors) return 0;
    if (rd32le(h + 32) != l->total_blocks * BLOCK_BYTES) return 0;
    return 1;
}

static unsigned fail(struct ra_cd_loader *l)
{
    l->state = RA_CD_ERROR;
    l->in_flight = 0;
    l->errors++;
    return RA_CD_EV_ERROR;
}

unsigned ra_cd_tick(struct ra_cd_loader *l, const struct ra_cd_io *io)
{
    unsigned events = RA_CD_EV_NONE;
    if (!l || !io || !io->issue || !io->poll || !io->native_busy)
        return RA_CD_EV_NONE;
    if (l->state == RA_CD_IDLE || l->state == RA_CD_DONE ||
        l->state == RA_CD_ERROR)
        return RA_CD_EV_NONE;

    if (l->in_flight) {
        int rc = io->poll(io->context);
        if (rc == 0) {
            if (++l->flight_ticks > l->timeout_ticks)
                return fail(l);
            return RA_CD_EV_NONE;
        }
        l->in_flight = 0;
        l->flight_ticks = 0;
        if (l->state == RA_CD_CANCELLING) {
            l->state = RA_CD_IDLE;
            return RA_CD_EV_NONE;
        }
        if (rc < 0) return fail(l);
        if (l->state == RA_CD_HEADER) {
            if (!header_valid(l)) return fail(l);
            l->state = RA_CD_LOADING;
        } else {
            l->slots_loaded += l->flight_slots;
            l->flight_slots = 0;
            if (!l->head_reported &&
                l->slots_loaded >= l->head_slots) {
                l->head_reported = 1;
                events |= RA_CD_EV_HEAD;
            }
            if (l->slots_loaded >= l->slots_total) {
                l->state = RA_CD_DONE;
                return events | RA_CD_EV_DONE;
            }
        }
    }

    if (l->state == RA_CD_CANCELLING) {
        l->state = RA_CD_IDLE;
        return RA_CD_EV_NONE;
    }

    /* Prefetch pause: head resident, waiting for adoption.  The
     * cache still belongs to the playing stream. */
    if (l->head_only && l->state == RA_CD_LOADING &&
        l->slots_loaded >= l->head_slots)
        return events;

    /* Sync-read hold: completion above is reported, but no new
     * chunk is issued until the caller clears hold_issue. */
    if (l->hold_issue) return events;

    /* Issue the next chunk only while the native CD path is idle;
     * native work always wins the drive between chunks. */
    if (io->native_busy(io->context)) {
        l->yields++;
        return events;
    }
    if (l->state == RA_CD_HEADER) {
        if (io->issue(io->context, l->file_lba, 1, l->header) != 0) {
            l->yields++;
            return events;
        }
        l->flight_slots = 0;
    } else {
        uint32_t remain = l->slots_total - l->slots_loaded;
        uint32_t n = remain < l->chunk_slots ? remain : l->chunk_slots;
        uint32_t lba = l->file_lba + 1u +
                       l->slots_loaded * slot_pair_sectors(l);
        uint8_t *base = (l->head_dst &&
                         l->slots_loaded < l->head_slots)
                            ? l->head_dst : l->cache;
        uint8_t *dst = base +
                       l->slots_loaded * 2u * l->slot_blocks * BLOCK_BYTES;
        if (io->issue(io->context, lba, n * slot_pair_sectors(l),
                      dst) != 0) {
            l->yields++;
            return events;
        }
        l->flight_slots = n;
    }
    l->in_flight = 1;
    l->flight_ticks = 0;
    l->chunks_issued++;
    return events;
}

int ra_cd_cancel(struct ra_cd_loader *l, const struct ra_cd_io *io)
{
    if (!l) return 1;
    if (l->state == RA_CD_IDLE || l->state == RA_CD_DONE ||
        l->state == RA_CD_ERROR) {
        l->state = RA_CD_IDLE;
        l->in_flight = 0;
        return 1;
    }
    if (!l->in_flight) {
        l->state = RA_CD_IDLE;
        return 1;
    }
    if (l->state != RA_CD_CANCELLING) {
        l->state = RA_CD_CANCELLING;
        if (io && io->abort) io->abort(io->context);
    }
    /* Settle on the next tick's poll; DMA may still land. */
    return 0;
}
