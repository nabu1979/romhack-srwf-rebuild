#ifndef ROUTE_A_CD_H
#define ROUTE_A_CD_H
#include <stdint.h>

/* Route A PoC-B CD loader state machine (host model).
 *
 * Loads one RAS2 stream (tools/route_a_ras2.py) out of the
 * single RASALL.BIN container on disc into
 * the expanded-RAM cache in slot-pair chunks: interleaved
 * L/R slot pairs in file order, starting after the RAS2 header
 * sector.  The header sector itself is not read (TRIAL58): the
 * config table carries total/pitch/file_sectors verified at
 * build time against the container slice, and the extra issue
 * (idle-gap wait plus a 1-sector read) only delayed head
 * arrival.  Playback may start once head_slots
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
    uint8_t in_flight;   /* reads issued, not yet completed (<=4) */
    uint8_t max_flight;  /* resident raises to 4 while queue-behind
                          * issue is active, so the next chunk is
                          * already queued behind the head chunk
                          * instead of behind the whole native
                          * generation backlog (section 46) */
    /* TRIAL09: when set, poll/completion still run but no new
     * chunk is issued this drive.  The resident sets it on the
     * drive that may observe a completion, so at least one
     * main-loop frame with an idle native queue separates
     * chunks (native synchronous reads need that window). */
    uint8_t hold_issue;
    uint32_t container_offset_sectors;
    uint32_t file_sectors;
    uint32_t total_blocks;
    uint32_t slot_blocks;
    uint32_t slots_total;
    uint32_t slots_loaded;
    uint32_t head_slots;
    uint32_t chunk_slots;    /* slot pairs per CD read */
    uint32_t flight_slots[4]; /* slot pairs per queued read, FIFO */
    uint32_t slots_issued;   /* frontier including in-flight reads */
    uint32_t flight_ticks;   /* ticks since issue, for timeout */
    uint32_t timeout_ticks;
    uint8_t *cache;          /* interleaved slot pairs land here */
    /* Diagnostics. */
    uint32_t chunks_issued;
    uint32_t yields;         /* ticks deferred to native CD work */
    uint32_t errors;
    uint8_t header[2048];
};

void ra_cd_init(struct ra_cd_loader *);
/* Begin loading; head_slots/chunk_slots are in slot pairs.
 * Returns 0 on success, -1 on bad geometry. */
int ra_cd_begin(struct ra_cd_loader *, uint32_t container_offset_sectors,
                uint32_t file_sectors, uint32_t total_blocks,
                uint32_t slot_blocks, uint32_t head_slots,
                uint32_t chunk_slots, uint8_t *cache);
/* As ra_cd_begin, but the first start_slots slot pairs are
 * already resident in cache (same-track cache reuse after a
 * stop, TRIAL58): loading resumes at that frontier and head is
 * reported immediately if start_slots >= head_slots. */
int ra_cd_begin_at(struct ra_cd_loader *, uint32_t container_offset_sectors,
                   uint32_t file_sectors, uint32_t total_blocks,
                   uint32_t slot_blocks, uint32_t head_slots,
                   uint32_t chunk_slots, uint8_t *cache,
                   uint32_t start_slots);
/* Advance one tick; returns ra_cd_event bits raised this tick. */
unsigned ra_cd_tick(struct ra_cd_loader *, const struct ra_cd_io *);
/* Cancel; returns 1 once no read is in flight (cache reusable). */
int ra_cd_cancel(struct ra_cd_loader *, const struct ra_cd_io *);
/* Blocks resident so far, capped at total_blocks. */
uint32_t ra_cd_loaded_blocks(const struct ra_cd_loader *);
#endif
