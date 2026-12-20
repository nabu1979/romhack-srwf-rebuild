/* Native CD queue binding; see route_a_cd_hw.h and docs
 * ROUTE_A_STREAMING_POC.md section 16 for the analysis behind
 * every address used here. */
#include <stdint.h>
#include "route_a_cd_hw.h"
#include "route_a_addresses.h"

extern int ra_native_cd_queue(int file_id, int offset, void *dst,
                              int size);
extern int ra_native_cd_slot_done(int slot);

#define CD_HEADER RA_ADDR_CD_HEADER
#define CD_SLOTS RA_ADDR_CD_SLOTS
#define CD_SLOT_BYTES 0x24u

volatile unsigned ra_cd_hw_diag[8];
static unsigned current_file_id;
static int our_slots[4] = { -1, -1, -1, -1 };
static int queue_behind;

static uint32_t rd32(uint32_t addr) { return *(volatile uint32_t *)addr; }

unsigned ra_cd_hw_queue_state(void)
{
    return (rd32(CD_HEADER) & 0xffu) |
           ((rd32(CD_HEADER + 4u) & 0xffu) << 8) |
           (((rd32(CD_HEADER + 8u) + 1u) & 0xffu) << 16);
}

static int hw_native_busy(void *ctx)
{
    (void)ctx;
    /* Idle only: driver in queue-processing state and no
     * pending requests.  Anything else (initial search,
     * native load, XA voice, shell re-init) defers us.  The
     * running index (header +8) stays stale after completion
     * and must not be tested; see route_a_cd_hw.h. */
    return !ra_cd_hw_queue_idle(rd32(CD_HEADER), rd32(CD_HEADER + 4u));
}

static int hw_poll(void *ctx);

int ra_cd_hw_queue_idle_now(void)
{
    return ra_cd_hw_queue_idle(rd32(CD_HEADER), rd32(CD_HEADER + 4u));
}

static int hw_issue(void *ctx, uint32_t sector_offset, uint32_t sectors,
                    uint8_t *dst)
{
    int slot, i;
    (void)ctx;
    if (!queue_behind && hw_native_busy(0)) return -1;
    /* At most four resident chunks in the native queue (the
     * loader's pipeline); a fifth would lose slot tracking
     * and its DMA could land under a later load. */
    i = -1;
    {
        int k;
        for (k = 0; k < 4; k++)
            if (our_slots[k] < 0) { i = k; break; }
    }
    if (i < 0) return -1;
    slot = ra_native_cd_queue((int)current_file_id,
                              (int)(sector_offset * 2048u), dst,
                              (int)(sectors * 2048u));
    if (slot < 0 || slot >= 8) {
        ra_cd_hw_diag[1]++;
        return -1;
    }
    our_slots[i] = slot;
    ra_cd_hw_diag[0]++;
    ra_cd_hw_diag[2] = (unsigned)slot;
    return 0;
}

static int slot_done(int slot)
{
    uint32_t state;
    if (slot < 0) return 1;
    state = rd32(CD_SLOTS + (uint32_t)slot * CD_SLOT_BYTES);
    return state == 0x80u || state == 0x81u || state == 0x8au;
}

/* Completion of the oldest queued chunk only; the loader
 * polls once per tick and issues in FIFO order.  This is
 * the only consuming poll: hw_issue and the slot queries
 * peek with slot_done instead, because consuming a
 * completion there would leave the loader's slots_loaded
 * permanently behind the issued frontier (TRIAL58 first
 * pipeline build: 8 underruns with a full cache). */
static int hw_poll(void *ctx)
{
    (void)ctx;
    if (our_slots[0] < 0) return 1;
    if (!slot_done(our_slots[0])) return 0;
    {
        int k;
        for (k = 0; k < 3; k++) our_slots[k] = our_slots[k + 1];
        our_slots[3] = -1;
    }
    return 1;
}

static void hw_abort(void *ctx)
{
    /* No per-slot cancel in the native queue: the chunk runs to
     * completion (<=8 sectors) and the loader's CANCELLING state
     * waits for poll, keeping the cache un-reused meanwhile. */
    (void)ctx;
}

static const struct ra_cd_io hw_io = {
    0, hw_issue, hw_poll, hw_native_busy, hw_abort
};

const struct ra_cd_io *ra_cd_hw_io(void) { return &hw_io; }

void ra_cd_hw_set_file(unsigned file_id) { current_file_id = file_id; }

void ra_cd_hw_set_queue_behind(int on) { queue_behind = on; }

int ra_cd_hw_our_slot_active(void)
{
    int k;
    for (k = 0; k < 4; k++)
        if (our_slots[k] >= 0 && !slot_done(our_slots[k]))
            return 1;
    return 0;
}

int ra_cd_hw_our_slot_index(void)
{
    int k;
    for (k = 0; k < 4; k++)
        if (our_slots[k] >= 0 && !slot_done(our_slots[k]))
            return our_slots[k];
    return -1;
}

int ra_cd_hw_is_our_slot(int slot)
{
    int k;
    if (slot < 0 || slot_done(slot)) return 0;
    for (k = 0; k < 4; k++)
        if (slot == our_slots[k]) return 1;
    return 0;
}
