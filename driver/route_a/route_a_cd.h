#ifndef ROUTE_A_CD_H
#define ROUTE_A_CD_H
#include <stdint.h>

/* Route A PoC-B CD loader state machine (host model).
 *
 * Loads a RAS2 stream file (tools/route_a_ras2.py) from disc into
 * the expanded-RAM cache in slot-pair chunks: header sector first
 * (validated against the build-time config), then interleaved
 * L/R slot pairs in file order.  Playback may start once head_slots
 * are resident (RA_CD_EV_HEAD); loading continues in the
 * background until the whole track is cached (RA_CD_EV_DONE),
 * after which the loop wrap needs no further CD traffic.
 *
 * Arbitration policy (the mechanism that talks to the drive is
 * injected): a chunk is issued only while the native CD path is
 * idle, and a chunk is one slot pair (8 sectors, ~53ms of 2x
 * transfer) by default, so a native request arriving mid-chunk
 * waits at most one chunk if the native path serializes behind
 * the in-flight read.  Whether it does is a property of the
 * injected mechanism (native request queue vs direct control),
 * not of this model; see docs/ROUTE_A_STREAMING_POC.md section 16.
 *
 * All state advances from ra_cd_tick(); nothing blocks.  A chunk
 * that neither completes nor errors within timeout_ticks, a poll
 * error, or a header mismatch raises RA_CD_EV_ERROR once and the
 * loader stops; the caller decides the fallback (native Play).
 */

enum ra_cd_state {
    RA_CD_IDLE = 0,
    RA_CD_HEADER,      /* header sector read in flight or pending */
    RA_CD_LOADING,     /* slot-pair chunks */
    RA_CD_DONE,
    RA_CD_ERROR,
    RA_CD_CANCELLING   /* waiting for an in-flight read to settle */
};

enum ra_cd_event {
    RA_CD_EV_NONE = 0,
    RA_CD_EV_HEAD = 1,   /* head_slots resident: playback may start */
    RA_CD_EV_DONE = 2,   /* whole track cached */
    RA_CD_EV_ERROR = 4
};

struct ra_cd_io {
    void *context;
    /* Issue a read of sectors Form-1 sectors at lba into dst.
     * Returns 0 if accepted (exactly one read in flight at a
     * time), nonzero if refused (nothing issued; retry later). */
    int (*issue)(void *, uint32_t lba, uint32_t sectors, uint8_t *dst);
    /* 0 = still pending, 1 = completed, -1 = error. */
    int (*poll)(void *);
    /* 1 while the native CD path is busy or has queued work. */
    int (*native_busy)(void *);
    /* Best-effort abort of the in-flight read; may be NULL.  The
     * loader still waits for poll() to settle before reporting
     * idle, because DMA may land in the cache until then. */
    void (*abort)(void *);
};

struct ra_cd_loader {
    uint8_t state;
    uint8_t head_reported;
    uint8_t in_flight;
    /* TRIAL06 early prefetch: while head_only is set the loader
     * stops issuing once head_slots are resident, and head slots
     * land in head_dst instead of the cache, so prefetching the
     * next track during the native fade/load sequence does not
     * overwrite the cache the playing stream is still reading.
     * ra_cd_adopt() clears head_only; the caller copies head_dst
     * into the cache before starting playback.  head_slots must
     * be a multiple of chunk_slots so no chunk straddles the
     * head/cache boundary. */
    uint8_t head_only;
    /* TRIAL07 sync-read hold: while set, ra_cd_tick still polls
     * an in-flight chunk to completion (and reports head/done)
     * but issues nothing new.  The native synchronous read
     * returns -1 unless the CD driver is in queue state 2, and
     * the loader re-issuing at the driver entry left no idle
     * window for it (options screen never opened, section 23);
     * the sync veneer holds issuing, drives the native driver
     * until the queue is idle, then lets the native read queue
     * ahead of the next chunk. */
    uint8_t hold_issue;
    uint32_t file_lba;
    uint32_t file_sectors;
    uint32_t total_blocks;
    uint32_t slot_blocks;
    uint32_t slots_total;
    uint32_t slots_loaded;
    uint32_t head_slots;
    uint32_t chunk_slots;    /* slot pairs per CD read */
    uint32_t flight_slots;   /* slot pairs in the in-flight read */
    uint32_t flight_ticks;   /* ticks since issue, for timeout */
    uint32_t timeout_ticks;
    uint8_t *cache;          /* interleaved slot pairs land here */
    uint8_t *head_dst;       /* head slots land here if non-NULL */
    /* Diagnostics. */
    uint32_t chunks_issued;
    uint32_t yields;         /* ticks deferred to native CD work */
    uint32_t errors;
    uint8_t header[2048];
};

void ra_cd_init(struct ra_cd_loader *);
/* Begin loading; head_slots/chunk_slots are in slot pairs.
 * Returns 0 on success, -1 on bad geometry. */
int ra_cd_begin(struct ra_cd_loader *, uint32_t file_lba,
                uint32_t file_sectors, uint32_t total_blocks,
                uint32_t slot_blocks, uint32_t head_slots,
                uint32_t chunk_slots, uint8_t *cache);
/* Begin in head-only prefetch mode: head slots go to head_dst
 * and issuing stops at head_slots until ra_cd_adopt(). */
int ra_cd_begin_prefetch(struct ra_cd_loader *, uint32_t file_lba,
                         uint32_t file_sectors, uint32_t total_blocks,
                         uint32_t slot_blocks, uint32_t head_slots,
                         uint32_t chunk_slots, uint8_t *cache,
                         uint8_t *head_dst);
/* Adopt a prefetch: resume issuing past the head. */
void ra_cd_adopt(struct ra_cd_loader *);
/* Advance one tick; returns ra_cd_event bits raised this tick. */
unsigned ra_cd_tick(struct ra_cd_loader *, const struct ra_cd_io *);
/* Cancel; returns 1 once no read is in flight (cache reusable). */
int ra_cd_cancel(struct ra_cd_loader *, const struct ra_cd_io *);
/* Blocks resident so far, capped at total_blocks. */
uint32_t ra_cd_loaded_blocks(const struct ra_cd_loader *);
#endif
