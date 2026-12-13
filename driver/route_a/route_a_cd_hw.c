/* Native CD queue binding; see route_a_cd_hw.h and docs
 * ROUTE_A_STREAMING_POC.md section 16 for the analysis behind
 * every address used here. */
#include <stdint.h>
#include "route_a_cd_hw.h"

extern int ra_native_cd_queue(int file_id, int offset, void *dst,
                              int size);
extern int ra_native_cd_slot_done(int slot);

#define CD_HEADER 0x8014fec8u
#define CD_SLOTS 0x80154618u
#define CD_SLOT_BYTES 0x24u

volatile unsigned ra_cd_hw_diag[8];
static unsigned current_file_id;
static int our_slot = -1;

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

static int hw_issue(void *ctx, uint32_t sector_offset, uint32_t sectors,
                    uint8_t *dst)
{
    int slot;
    (void)ctx;
    if (hw_native_busy(0)) return -1;
    slot = ra_native_cd_queue((int)current_file_id,
                              (int)(sector_offset * 2048u), dst,
                              (int)(sectors * 2048u));
    if (slot < 0 || slot >= 8) {
        ra_cd_hw_diag[1]++;
        return -1;
    }
    our_slot = slot;
    ra_cd_hw_diag[0]++;
    ra_cd_hw_diag[2] = (unsigned)slot;
    return 0;
}

static int hw_poll(void *ctx)
{
    uint32_t state;
    (void)ctx;
    if (our_slot < 0) return 1;
    state = rd32(CD_SLOTS + (uint32_t)our_slot * CD_SLOT_BYTES);
    if (state == 0x80u || state == 0x81u || state == 0x8au) {
        our_slot = -1;
        return 1;
    }
    if (state == 0x82u) return 0; /* native error retry in flight */
    return 0;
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

int ra_cd_hw_our_slot_active(void)
{
    return our_slot >= 0 && !hw_poll(0);
}

int ra_cd_hw_recover_stuck(void)
{
    uint32_t state;
    if (our_slot < 0) return 0;
    state = rd32(CD_SLOTS + (uint32_t)our_slot * CD_SLOT_BYTES);
    if (state == 0x80u || state == 0x81u || state == 0x8au) {
        our_slot = -1;
        return 0;
    }
    *(volatile uint32_t *)(CD_SLOTS +
                           (uint32_t)our_slot * CD_SLOT_BYTES) =
        0x8au;
    if (rd32(CD_HEADER + 4u) > 0u)
        *(volatile uint32_t *)(CD_HEADER + 4u) =
            rd32(CD_HEADER + 4u) - 1u;
    if ((int)rd32(CD_HEADER + 8u) == our_slot)
        *(volatile uint32_t *)(CD_HEADER + 8u) = 0xffffffffu;
    ra_cd_hw_diag[3]++;
    our_slot = -1;
    return 1;
}
