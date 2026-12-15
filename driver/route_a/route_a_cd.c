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

int ra_cd_begin_at(struct ra_cd_loader *l,
                   uint32_t container_offset_sectors,
                   uint32_t file_sectors, uint32_t total_blocks,
                   uint32_t slot_blocks, uint32_t head_slots,
                   uint32_t chunk_slots, uint8_t *cache,
                   uint32_t start_slots)
{
    uint32_t slots_total;
    if (!l || !cache || !slot_blocks || !chunk_slots || !total_blocks)
        return -1;
    if ((2u * slot_blocks * BLOCK_BYTES) % SECTOR_BYTES)
        return -1;
    slots_total = (total_blocks + slot_blocks - 1u) / slot_blocks;
    if (file_sectors != 1u + slots_total *
            (2u * slot_blocks * BLOCK_BYTES / SECTOR_BYTES))
        return -1;
    if (head_slots > slots_total) head_slots = slots_total;
    if (start_slots > slots_total) return -1;
    /* No header-sector read: geometry is build-time verified
     * (see route_a_cd.h).  RA_CD_HEADER remains in the enum
     * for diag compatibility but is no longer entered. */
    l->state = start_slots >= slots_total ? RA_CD_DONE
                                          : RA_CD_LOADING;
    l->head_reported = start_slots >= head_slots;
    l->in_flight = 0;
    l->max_flight = 1;
    l->hold_issue = 0;
    l->container_offset_sectors = container_offset_sectors;
    l->file_sectors = file_sectors;
    l->total_blocks = total_blocks;
    l->slot_blocks = slot_blocks;
    l->slots_total = slots_total;
    l->slots_loaded = start_slots;
    l->slots_issued = start_slots;
    l->head_slots = head_slots;
    l->chunk_slots = chunk_slots;
    l->flight_slots[0] = l->flight_slots[1] =
        l->flight_slots[2] = l->flight_slots[3] = 0;
    l->flight_ticks = 0;
    l->cache = cache;
    l->chunks_issued = 0;
    l->yields = 0;
    l->errors = 0;
    return 0;
}

int ra_cd_begin(struct ra_cd_loader *l, uint32_t container_offset_sectors,
                uint32_t file_sectors, uint32_t total_blocks,
                uint32_t slot_blocks, uint32_t head_slots,
                uint32_t chunk_slots, uint8_t *cache)
{
    return ra_cd_begin_at(l, container_offset_sectors, file_sectors,
                          total_blocks, slot_blocks, head_slots,
                          chunk_slots, cache, 0);
}

uint32_t ra_cd_loaded_blocks(const struct ra_cd_loader *l)
{
    uint32_t blocks = l->slots_loaded * l->slot_blocks;
    return blocks > l->total_blocks ? l->total_blocks : blocks;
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
            /* Still issue a second chunk behind the first
             * when pipelining; fall through to issue. */
            if (l->in_flight >= l->max_flight ||
                l->state == RA_CD_CANCELLING)
                return RA_CD_EV_NONE;
        } else {
            l->in_flight--;
            l->flight_ticks = 0;
            if (l->state == RA_CD_CANCELLING) {
                if (!l->in_flight) l->state = RA_CD_IDLE;
                return RA_CD_EV_NONE;
            }
            if (rc < 0) return fail(l);
            l->slots_loaded += l->flight_slots[0];
            l->flight_slots[0] = l->flight_slots[1];
            l->flight_slots[1] = l->flight_slots[2];
            l->flight_slots[2] = l->flight_slots[3];
            l->flight_slots[3] = 0;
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
        if (!l->in_flight) l->state = RA_CD_IDLE;
        return RA_CD_EV_NONE;
    }

    if (l->hold_issue) {
        l->yields++;
        return events;
    }
    /* Issue the next chunk only while the native CD path is idle;
     * native work always wins the drive between chunks.  The
     * injected issue may queue behind native work instead
     * (queue-behind head issue), in which case native_busy
     * still reports busy and the resident clears hold_issue
     * only in that mode; see route_a_cd_hw.h. */
    while (l->in_flight < l->max_flight &&
           l->slots_issued < l->slots_total) {
        uint32_t remain = l->slots_total - l->slots_issued;
        uint32_t n = remain < l->chunk_slots ? remain : l->chunk_slots;
        uint32_t lba = l->container_offset_sectors + 1u +
                       l->slots_issued * slot_pair_sectors(l);
        uint8_t *dst = l->cache +
                       l->slots_issued * 2u * l->slot_blocks * BLOCK_BYTES;
        if (l->in_flight == 0 && io->native_busy(io->context)) {
            l->yields++;
            break;
        }
        if (io->issue(io->context, lba, n * slot_pair_sectors(l),
                      dst) != 0) {
            l->yields++;
            break;
        }
        if (l->in_flight == 0)
            l->flight_ticks = 0;
        if (l->in_flight < 4)
            l->flight_slots[l->in_flight] = n;
        l->in_flight++;
        l->slots_issued += n;
        l->chunks_issued++;
    }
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
