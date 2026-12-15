#include "route_a_cd.h"
#include "route_a_cd_hw.h"
#include "srwf_route_a.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Fake disc: RAS2 file image in memory.  issue() records the read,
 * poll() completes it after a fixed number of ticks by copying the
 * sectors into dst, like CD DMA would. */
#define SLOT_BLOCKS 512
#define TOTAL_BLOCKS 150200
#define SLOTS 294
#define FILE_SECTORS 2353
static uint8_t disc[FILE_SECTORS * 2048];
static uint8_t cache[SLOTS * 2 * SLOT_BLOCKS * 16];

static struct {
    int busy_ticks;      /* ticks until the in-flight read lands */
    uint32_t lba, sectors;
    uint8_t *dst;
    int native_busy;     /* test-controlled */
    int fail_next_poll;
    unsigned issues;
} fake;

static int fake_issue(void *ctx, uint32_t lba, uint32_t sectors,
                      uint8_t *dst)
{
    (void)ctx;
    assert(fake.busy_ticks == 0);
    assert(lba + sectors <= FILE_SECTORS);
    fake.lba = lba;
    fake.sectors = sectors;
    fake.dst = dst;
    fake.busy_ticks = 3;
    fake.issues++;
    return 0;
}
static int fake_poll(void *ctx)
{
    (void)ctx;
    if (fake.fail_next_poll) {
        fake.fail_next_poll = 0;
        fake.busy_ticks = 0;
        return -1;
    }
    if (fake.busy_ticks == 0) return 1;
    if (--fake.busy_ticks > 0) return 0;
    memcpy(fake.dst, disc + fake.lba * 2048, fake.sectors * 2048);
    return 1;
}
/* FIFO fake: up to two reads queued, each lands 5 ticks
 * after the previous one (queue-behind pipeline). */
static struct {
    struct { uint32_t lba, sectors; uint8_t *dst; int ticks; } q[4];
    int n;
    unsigned issues;
} fifo;
static int fifo_issue(void *ctx, uint32_t lba, uint32_t sectors,
                      uint8_t *dst)
{
    (void)ctx;
    assert(fifo.n < 4);
    fifo.q[fifo.n].lba = lba;
    fifo.q[fifo.n].sectors = sectors;
    fifo.q[fifo.n].dst = dst;
    fifo.q[fifo.n].ticks = 5;
    fifo.n++;
    fifo.issues++;
    return 0;
}
static int fifo_poll(void *ctx)
{
    (void)ctx;
    if (!fifo.n) return 1;
    if (--fifo.q[0].ticks > 0) return 0;
    memcpy(fifo.q[0].dst, disc + fifo.q[0].lba * 2048,
           fifo.q[0].sectors * 2048);
    fifo.q[0] = fifo.q[1];
    fifo.q[1] = fifo.q[2];
    fifo.q[2] = fifo.q[3];
    fifo.n--;
    return 1;
}
static int fake_native_busy(void *ctx)
{
    (void)ctx;
    return fake.native_busy;
}

static void build_disc_geo(uint32_t total_blocks, uint32_t slots,
                           uint32_t file_sectors, uint32_t intro)
{
    uint32_t i;
    memset(disc, 0, sizeof disc);
    memcpy(disc, "RAS2", 4);
    /* rate, pitch, intro, loop, total, intro_end, loop_end,
     * channel_bytes, slot_blocks, file_sectors */
    uint32_t fields[] = {44100, 4096, intro, total_blocks - intro,
                         total_blocks, 29005, 4205587,
                         total_blocks * 16, SLOT_BLOCKS, file_sectors};
    memcpy(disc + 4, fields, sizeof fields);
    for (i = 0; i < slots; i++) {
        /* L slot filled with slot index, R slot with 255-index. */
        memset(disc + (1 + i * 8) * 2048, (int)(i % 251), 8192);
        memset(disc + (1 + i * 8 + 4) * 2048, (int)(255 - i % 251),
               8192);
    }
}

static void build_disc(void)
{
    build_disc_geo(TOTAL_BLOCKS, SLOTS, FILE_SECTORS, 1036);
}

int main(void)
{
    struct ra_cd_loader l;
    struct ra_cd_io io = {0, fake_issue, fake_poll, fake_native_busy, 0};
    unsigned events = 0;
    int ticks = 0, head_tick = -1;

    /* Queue idle test (TRIAL01 regression): the native driver
     * returns to state 2 with pending 0 after a load completes
     * but leaves the running index pointing at the finished
     * slot, so idle must not consult running.  State 2 with
     * pending 0 is idle; running (3), initial search (0/1),
     * shell error (5) and any pending work are not. */
    assert(ra_cd_hw_queue_idle(2, 0));
    assert(!ra_cd_hw_queue_idle(2, 1));
    assert(!ra_cd_hw_queue_idle(3, 0));
    assert(!ra_cd_hw_queue_idle(0, 0));
    assert(!ra_cd_hw_queue_idle(1, 0));
    assert(!ra_cd_hw_queue_idle(5, 0));

    build_disc();
    memset(&fake, 0, sizeof fake);
    ra_cd_init(&l);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       12, 1, cache) == 0);
    /* Native busy defers issue without error. */
    fake.native_busy = 1;
    assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE);
    assert(l.yields == 1 && fake.issues == 0);
    fake.native_busy = 0;
    while (!(events & RA_CD_EV_DONE) && ticks < 100000) {
        events = ra_cd_tick(&l, &io);
        assert(!(events & RA_CD_EV_ERROR));
        ticks++;
        if ((events & RA_CD_EV_HEAD) && head_tick < 0) {
            head_tick = ticks;
            assert(l.slots_loaded >= 12);
            assert(ra_cd_loaded_blocks(&l) == 12 * SLOT_BLOCKS);
        }
    }
    assert(head_tick > 0);
    assert(l.state == RA_CD_DONE);
    assert(ra_cd_loaded_blocks(&l) == TOTAL_BLOCKS);
    /* 294 slot pairs, one pair per chunk; no header read. */
    assert(fake.issues == SLOTS);
    /* Cache holds interleaved slot pairs. */
    assert(cache[0] == 0 && cache[8192] == 255);
    assert(cache[2 * 8192] == 1 && cache[3 * 8192] == 254);

    /* Player reads the interleaved cache; head-start underrun
     * inserts silence and slips instead of playing garbage. */
    {
        static uint8_t ring[2][2048 * 16];
        struct sra_player p;
        struct sra_track track;
        struct sra_io pio;
        uint32_t gen;
        int slot;
        memset(&track, 0, sizeof track);
        track.left = cache;
        track.right = 0;
        track.intro_blocks = 1036;
        track.total_blocks = TOTAL_BLOCKS;
        track.pitch = 0x1000;
        track.layout = 1;
        /* Reuse fake SPU writes into ring via a small shim: use
         * the model with io callbacks defined below through
         * globals. */
        extern int test_spu_write(void *, unsigned, uint32_t,
                                  const uint8_t *, uint32_t);
        extern void test_key_on(void *, uint16_t);
        extern void test_key_off(void *);
        extern void test_set_volume(void *, uint16_t, uint16_t);
        pio.context = ring;
        pio.spu_write = test_spu_write;
        pio.key_on = test_key_on;
        pio.key_off = test_key_off;
        pio.set_volume = test_set_volume;
        sra_init(&p, 2048, SLOT_BLOCKS);
        assert(sra_start(&p, &track, 12 * SLOT_BLOCKS, pio, &gen)
               == SRA_OK);
        /* Ring slot 0 = L slot 0 (byte 0), R slot 0 (byte 255). */
        assert(ring[0][0] == 0 && ring[1][0] == 255);
        /* Ring slot 1 = source slot 1. */
        assert(ring[0][SLOT_BLOCKS * 16] == 1);
        assert(ring[1][SLOT_BLOCKS * 16] == 254);
        for (slot = 0; slot < 20; slot++)
            assert(sra_on_slot_done(&p, gen) == SRA_OK);
        /* Only 12 slots were loaded; refills past the frontier
         * underran and the source slipped, never skipped. */
        assert(p.underruns > 0);
        assert(p.abs_copied == 12 * SLOT_BLOCKS);
        assert(sra_set_loaded(&p, gen, TOTAL_BLOCKS) == SRA_OK);
        for (slot = 0; slot < 8; slot++)
            assert(sra_on_slot_done(&p, gen) == SRA_OK);
        assert(p.abs_copied > 12 * SLOT_BLOCKS);
    }

    /* TRIAL58 cache reuse: begin_at with the head already
     * resident reports no head event (head_reported preset),
     * issues only the remaining chunks, and a full-cache
     * begin_at is DONE immediately with no issues. */
    memset(&fake, 0, sizeof fake);
    ra_cd_init(&l);
    assert(ra_cd_begin_at(&l, 0, FILE_SECTORS, TOTAL_BLOCKS,
                          SLOT_BLOCKS, 8, 2, cache, 8) == 0);
    assert(l.state == RA_CD_LOADING && l.head_reported);
    assert(l.slots_loaded == 8);
    events = 0; ticks = 0;
    while (!(events & RA_CD_EV_DONE) && ticks++ < 100000) {
        unsigned ev = ra_cd_tick(&l, &io);
        assert(!(ev & RA_CD_EV_HEAD));
        assert(!(ev & RA_CD_EV_ERROR));
        events |= ev;
    }
    assert(events & RA_CD_EV_DONE);
    assert(fake.issues == (SLOTS - 8 + 1) / 2);
    memset(&fake, 0, sizeof fake);
    assert(ra_cd_begin_at(&l, 0, FILE_SECTORS, TOTAL_BLOCKS,
                          SLOT_BLOCKS, 8, 2, cache, SLOTS) == 0);
    assert(l.state == RA_CD_DONE);
    assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE);
    assert(fake.issues == 0);
    assert(ra_cd_begin_at(&l, 0, FILE_SECTORS, TOTAL_BLOCKS,
                          SLOT_BLOCKS, 8, 2, cache, SLOTS + 1) != 0);

    /* Cancel waits for the in-flight read to settle. */
    memset(&fake, 0, sizeof fake);
    ra_cd_init(&l);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       12, 1, cache) == 0);
    assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE); /* chunk issued */
    assert(ra_cd_cancel(&l, &io) == 0);
    ticks = 0;
    while (!ra_cd_cancel(&l, &io) && ticks++ < 100)
        ra_cd_tick(&l, &io);
    assert(l.state == RA_CD_IDLE);

    /* TRIAL09 hold_issue: a drive that observes a completion
     * must not issue the next chunk in the same drive; the
     * following drive issues it.  A chunk completes under
     * hold, no chunk follows until hold clears. */
    memset(&fake, 0, sizeof fake);
    ra_cd_init(&l);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       12, 1, cache) == 0);
    assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE); /* chunk issued */
    assert(fake.issues == 1 && l.in_flight);
    l.hold_issue = 1;
    ticks = 0;
    while (l.in_flight && ticks++ < 100)
        ra_cd_tick(&l, &io);
    assert(!l.in_flight && l.state == RA_CD_LOADING);
    assert(fake.issues == 1); /* completion seen, nothing issued */
    l.hold_issue = 0;
    assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE);
    assert(fake.issues == 2 && l.in_flight);

    /* Two-song switching (TRIAL03): No.1 geometry loads to head
     * (24 slots), is cancelled mid-load with a chunk in flight,
     * No.10 geometry (107090 blocks, 210 slots, 1681 sectors,
     * intro 9362) then loads from the same cache to done, and
     * switching back to No.1 reloads cleanly.  The fake disc is
     * rebuilt per song, as the file ID switch would present a
     * different file; cache contents must follow the new song,
     * never the previous one. */
    {
        struct ra_cd_loader l2;
        unsigned ev2;
        int t2;
        build_disc();
        memset(&fake, 0, sizeof fake);
        memset(cache, 0xa5, sizeof cache);
        ra_cd_init(&l2);
        assert(ra_cd_begin(&l2, 0, FILE_SECTORS, TOTAL_BLOCKS,
                           SLOT_BLOCKS, 24, 1, cache) == 0);
        ev2 = 0; t2 = 0;
        while (!(ev2 & RA_CD_EV_HEAD) && t2++ < 10000)
            ev2 = ra_cd_tick(&l2, &io);
        assert(ev2 & RA_CD_EV_HEAD);
        assert(l2.slots_loaded >= 24);
        assert(ra_cd_loaded_blocks(&l2) == 24 * SLOT_BLOCKS);
        assert(cache[0] == 0 && cache[8192] == 255);
        /* Cancel with the next chunk in flight; cache must not be
         * reused until the read settles. */
        assert(l2.in_flight);
        t2 = 0;
        while (!ra_cd_cancel(&l2, &io) && t2++ < 100)
            ra_cd_tick(&l2, &io);
        assert(l2.state == RA_CD_IDLE);
        /* Switch to No.10 geometry on the same cache. */
        build_disc_geo(107090, 210, 1681, 9362);
        memset(&fake, 0, sizeof fake);
        memset(cache, 0x5a, sizeof cache);
        assert(ra_cd_begin(&l2, 0, 1681, 107090, SLOT_BLOCKS,
                           24, 1, cache) == 0);
        ev2 = 0; t2 = 0;
        while (!(ev2 & RA_CD_EV_DONE) && t2++ < 100000) {
            ev2 |= ra_cd_tick(&l2, &io);
            assert(!(ev2 & RA_CD_EV_ERROR));
        }
        assert(ev2 & RA_CD_EV_HEAD);
        assert(l2.state == RA_CD_DONE);
        assert(ra_cd_loaded_blocks(&l2) == 107090);
        assert(fake.issues == 210);
        assert(cache[0] == 0 && cache[8192] == 255);
        assert(cache[209 * 2 * 8192] == 209 % 251);
        /* Switch back to No.1; head content follows. */
        build_disc();
        memset(&fake, 0, sizeof fake);
        memset(cache, 0xa5, sizeof cache);
        assert(ra_cd_begin(&l2, 0, FILE_SECTORS, TOTAL_BLOCKS,
                           SLOT_BLOCKS, 24, 1, cache) == 0);
        ev2 = 0; t2 = 0;
        while (!(ev2 & RA_CD_EV_HEAD) && t2++ < 10000)
            ev2 = ra_cd_tick(&l2, &io);
        assert(ev2 & RA_CD_EV_HEAD);
        assert(cache[0] == 0 && cache[8192] == 255);
        assert(cache[23 * 2 * 8192] == 23);
    }

    /* TRIAL04 geometry: head 8 slots, chunk 2 slot pairs.
     * Head must arrive after 4 chunks, and the whole song in
     * ceil(294/2) requests. */
    build_disc();
    memset(&fake, 0, sizeof fake);
    memset(cache, 0xa5, sizeof cache);
    ra_cd_init(&l);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       8, 2, cache) == 0);
    events = 0; ticks = 0; head_tick = -1;
    while (!(events & RA_CD_EV_DONE) && ticks < 100000) {
        unsigned ev = ra_cd_tick(&l, &io);
        assert(!(ev & RA_CD_EV_ERROR));
        events |= ev;
        ticks++;
        if ((ev & RA_CD_EV_HEAD) && head_tick < 0) {
            head_tick = ticks;
            assert(l.slots_loaded == 8);
            /* 4 head chunks, plus the next chunk the same
             * tick issues after reporting head. */
            assert(fake.issues == 4 + 1);
            assert(ra_cd_loaded_blocks(&l) == 8 * SLOT_BLOCKS);
        }
    }
    assert(head_tick > 0);
    assert(l.state == RA_CD_DONE);
    assert(fake.issues == (SLOTS + 1) / 2);
    assert(cache[0] == 0 && cache[8192] == 255);
    assert(cache[293 * 2 * 8192] == 293 % 251);

    /* Start-failure retry reachability (TRIAL09): head arrival
     * leaves the loader in LOADING with head_reported set.  The
     * resident fallback cancels the load before re-arming, so
     * the loader must settle to IDLE and a fresh begin must
     * report head again.  Without the cancel the retry was
     * unreachable: begin only runs from IDLE/ERROR and head
     * never re-fires. */
    build_disc();
    memset(&fake, 0, sizeof fake);
    ra_cd_init(&l);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       8, 2, cache) == 0);
    events = 0; ticks = 0;
    while (!(events & RA_CD_EV_HEAD) && ticks++ < 10000)
        events = ra_cd_tick(&l, &io);
    assert(events & RA_CD_EV_HEAD);
    assert(l.state == RA_CD_LOADING && l.head_reported);
    /* Simulated start_cached failure: cancel, then re-begin. */
    ticks = 0;
    while (!ra_cd_cancel(&l, &io) && ticks++ < 100)
        ra_cd_tick(&l, &io);
    assert(l.state == RA_CD_IDLE);
    assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS, SLOT_BLOCKS,
                       8, 2, cache) == 0);
    events = 0; ticks = 0;
    while (!(events & RA_CD_EV_HEAD) && ticks++ < 10000)
        events = ra_cd_tick(&l, &io);
    assert(events & RA_CD_EV_HEAD);
    assert(l.slots_loaded == 8);
    assert(ra_cd_loaded_blocks(&l) == 8 * SLOT_BLOCKS);

    /* Container offset: a small RAS2 (5120 blocks, 10 slots,
     * 81 sectors) placed at sector 1000 of the container must
     * be read from there -- chunk issues offset-relative
     * (first chunk at offset+1, past the header sector),
     * cache content from the slice,
     * never from sector 0. */
    {
        uint32_t i;
        memset(disc, 0xee, sizeof disc);
        memcpy(disc + 1000 * 2048, "RAS2", 4);
        uint32_t fields[] = {44100, 4096, 100, 5020, 5120,
                             2800, 143360, 5120 * 16, SLOT_BLOCKS, 81};
        memcpy(disc + 1000 * 2048 + 4, fields, sizeof fields);
        for (i = 0; i < 10; i++) {
            memset(disc + (1001 + i * 8) * 2048, (int)(i + 40), 8192);
            memset(disc + (1001 + i * 8 + 4) * 2048, (int)(200 - i),
                   8192);
        }
        memset(&fake, 0, sizeof fake);
        memset(cache, 0xa5, sizeof cache);
        ra_cd_init(&l);
        assert(ra_cd_begin(&l, 1000, 81, 5120, SLOT_BLOCKS,
                           8, 2, cache) == 0);
        assert(ra_cd_tick(&l, &io) == RA_CD_EV_NONE);
        assert(fake.lba == 1001 && fake.sectors == 16);
        events = 0; ticks = 0;
        while (!(events & RA_CD_EV_DONE) && ticks++ < 10000) {
            events |= ra_cd_tick(&l, &io);
            assert(!(events & RA_CD_EV_ERROR));
        }
        assert(events & RA_CD_EV_HEAD);
        assert(l.state == RA_CD_DONE);
        assert(ra_cd_loaded_blocks(&l) == 5120);
        assert(fake.issues == 5);
        assert(cache[0] == 40 && cache[8192] == 200);
        assert(cache[9 * 2 * 8192] == 49);
        assert(cache[9 * 2 * 8192 + 8192] == 191);
    }

    /* Pipeline: max_flight 2 queues the second chunk behind
     * the first before either completes; slots_loaded still
     * advances in order and head fires at 8. */
    {
        struct ra_cd_io fio = {0, fifo_issue, fifo_poll,
                               fake_native_busy, 0};
        build_disc();
        memset(&fifo, 0, sizeof fifo);
        memset(&fake, 0, sizeof fake);
        fake.native_busy = 1; /* queue-behind: busy is ignored
                               * for the second chunk */
        ra_cd_init(&l);
        assert(ra_cd_begin(&l, 0, FILE_SECTORS, TOTAL_BLOCKS,
                           SLOT_BLOCKS, 8, 8, cache) == 0);
        l.max_flight = 4;
        /* First issue is still native-busy gated in the
         * model; the resident's queue-behind bypass lives
         * in the hw issue, so clear busy for issue one. */
        fake.native_busy = 0;
        assert(ra_cd_tick(&l, &fio) == RA_CD_EV_NONE);
        assert(fifo.issues == 4 && l.in_flight == 4);
        assert(l.slots_issued == 32 && l.slots_loaded == 0);
        events = 0; ticks = 0;
        while (!(events & RA_CD_EV_DONE) && ticks++ < 100000) {
            events |= ra_cd_tick(&l, &fio);
            assert(!(events & RA_CD_EV_ERROR));
            assert(l.in_flight <= 4);
            assert(l.slots_loaded <= l.slots_issued);
        }
        assert(events & RA_CD_EV_HEAD);
        assert(l.state == RA_CD_DONE);
        assert(l.slots_loaded == SLOTS);
        assert(cache[0] == 0 && cache[8192] == 255);
    }

    printf("route_a_cd tests ok (head_tick=%d)\n", head_tick);
    return 0;
}

int test_spu_write(void *ctx, unsigned ch, uint32_t off,
                   const uint8_t *data, uint32_t bytes)
{
    uint8_t (*ring)[2048 * 16] = ctx;
    assert(ch < 2 && off + bytes <= 2048 * 16);
    memcpy(ring[ch] + off, data, bytes);
    return 0;
}
void test_key_on(void *ctx, uint16_t pitch)
{ (void)ctx; assert(pitch == 0x1000); }
void test_key_off(void *ctx) { (void)ctx; }
void test_set_volume(void *ctx, uint16_t l, uint16_t r)
{ (void)ctx; assert(l == r); }
