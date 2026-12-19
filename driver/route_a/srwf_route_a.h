#ifndef SRWF_ROUTE_A_H
#define SRWF_ROUTE_A_H
#include <stdint.h>

/* Route A streaming BGM: host model of the PS1-side ring refill logic.
 *
 * Two SPU voices (L/R) loop forever over a small SPU-RAM ring per
 * channel (first block flag 4 = loop start, last block flags 3 =
 * end+repeat).  The CPU refills each ring slot as the playhead leaves
 * it (timing from the caller's tick scheduler), copying ADPCM
 * blocks from the expanded-RAM cache; the cache
 * source wraps from the track end back to the loop-start block.
 * Stored blocks carry flag byte 0; refill patches flags only on blocks
 * landing at ring positions 0 and ring_blocks-1.
 *
 * This file is the portable state machine only.  SPU register writes,
 * DMA, IRQ wiring, voice/RAM reservation against the native engine and
 * CD loading are injected callbacks / caller obligations, NOT done
 * here.  No game integration is claimed.
 *
 * Positions are absolute block counters from track start; the source
 * index of absolute block n is n while n < total_blocks, then
 * intro_blocks + (n - total_blocks) % loop_blocks.  loaded_blocks is
 * how much of the track the CD loader has put in cache so far; wrap
 * playback requires loaded_blocks == total_blocks.  If refill reaches
 * unloaded cache it inserts silence blocks, counts an underrun and
 * does not advance the source (playback time slips; it never plays
 * garbage).  Pause/resume granularity is one slot; the SPU has no
 * current-address register to refine it with (voice +12 is ENVX).
 */

enum sra_result { SRA_OK = 0, SRA_DEFERRED = 1,
                  SRA_INVALID = -1, SRA_STALE = -2 };

struct sra_track {
    const uint8_t *left;   /* intro+loop ADPCM blocks, flag bytes 0 */
    const uint8_t *right;
    uint32_t intro_blocks;
    uint32_t total_blocks; /* intro + one loop */
    uint16_t pitch;        /* SPU pitch register value */
    /* 0 = planar (left/right are the two channel streams);
     * 1 = interleaved slot pairs in one cache (RAS2 disc stream):
     * left is the cache base, each slot of slot_blocks holds the
     * L slot then the R slot, right is ignored.  The file slot
     * size must equal the player slot size. */
    uint8_t layout;
};

struct sra_io {
    void *context;
    /* Copy bytes into channel ring at byte offset (SPU DMA on
     * target).  Returns 0 on success, nonzero if nothing was
     * written (native transfer busy): the caller then retries
     * the same slot later and the source position does not
     * advance, so a deferred write cannot silently leave stale
     * ring content to be replayed as scattered duplication. */
    int (*spu_write)(void *, unsigned channel, uint32_t ring_offset,
                     const uint8_t *data, uint32_t bytes);
    void (*key_on)(void *, uint16_t pitch);
    void (*key_off)(void *);
    void (*set_volume)(void *, uint16_t left, uint16_t right);
};

struct sra_player {
    struct sra_track track;
    struct sra_io io;
    uint32_t ring_blocks;  /* per channel */
    uint32_t slot_blocks;  /* refill granularity, divides ring_blocks */
    uint32_t generation;
    uint32_t loaded_blocks;
    uint64_t abs_copied;   /* next absolute block to copy into ring */
    uint64_t abs_played;   /* absolute blocks the playhead has finished */
    uint32_t next_slot;    /* slot the playhead will finish next */
    uint32_t underruns;
    uint16_t volume;       /* 0..0x3fff, applied to both channels */
    uint8_t playing;
    uint8_t paused;
};

void sra_init(struct sra_player *, uint32_t ring_blocks, uint32_t slot_blocks);
/* Prefill the ring and key on.  loaded_blocks may be < total_blocks
 * (head start); the loader reports progress with sra_set_loaded. */
int sra_start(struct sra_player *, const struct sra_track *,
              uint32_t loaded_blocks, struct sra_io, uint32_t *generation);
int sra_set_loaded(struct sra_player *, uint32_t generation,
                   uint32_t loaded_blocks);
/* Call when the playhead finishes a slot (IRQ flag poll, with
 * the tick scheduler as watchdog/fallback).  Returns
 * SRA_DEFERRED if the ring write was refused; call again on a
 * later tick to retry the same slot. */
int sra_on_slot_done(struct sra_player *, uint32_t generation);
int sra_pause(struct sra_player *, uint32_t generation);
/* Refine abs_played before pause from a caller-side estimate:
 * abs_blocks must lie within [abs_played, abs_played+slot]. */
int sra_refine_played(struct sra_player *, uint32_t generation,
                      uint64_t abs_blocks);
/* Advance abs_played by whole blocks before a re-sync resume,
 * so playback restarts near the estimated playhead instead of
 * repeating from the last refill-completed slot.  Refused if
 * it would pass abs_copied (source not yet copied once, so
 * availability is unproven). */
int sra_advance_played(struct sra_player *, uint32_t generation,
                       uint32_t blocks);
int sra_resume(struct sra_player *, uint32_t generation);
int sra_stop(struct sra_player *, uint32_t generation);
int sra_set_volume(struct sra_player *, uint32_t generation, uint16_t volume);
#endif
