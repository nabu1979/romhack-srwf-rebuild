#ifndef ROUTE_A_SPU_H
#define ROUTE_A_SPU_H
#include <stdint.h>

/* Route A PoC-A: direct SPU register layer for the two reserved stream
 * voices.  Register map (PS1 SPU, base 0x1f801c00):
 *   voice v: +16v volume L/R (+0/+2), pitch +4, start addr>>3 +6,
 *            ADSR1 +8, ADSR2 +10, ENVX (envelope level) +12,
 *            repeat addr>>3 +14 (LSAX)
 *   There is NO current-address register: +12 is ENVX, not the
 *   playhead.  (TRIAL02 read it as the playhead; ENVX is constant
 *   at sustain, so no slot ever completed and the 1.30s ring
 *   repeated.)  LSAX readback cannot drive refill either:
 *   writing LSAX latches it against loop-start updates until
 *   the next key-on (PSXSPX; DuckStation ignore_loop_address),
 *   so TRIAL03's per-slot loop-start sensing went blind after
 *   the first lap's LSAX rewrite.  LSAX is written once, before
 *   key-on, to the ring start, and only sampled for diagnostics
 *   while playing; refill timing comes from tick counting.
 *   0x1f801d88/8a KON, d8c/8e KOF (write-only, single bits),
 *   d90/92 PMON, d94/96 NON, d98/9a EON (full-mask registers),
 *   da4 IRQ addr, da6 transfer addr>>3, da8 transfer data,
 *   daa SPUCNT, dae SPUSTAT.
 * DMA4 (SPU DMA) at 0x1f8010c0: MADR +0, BCR +4, CHCR +8,
 * DPCR 0x1f8010f0.
 *
 * The layer never touches master volume, reverb configuration or
 * voices outside the reserved pair, except clearing the reserved
 * bits in PMON/NON/EON and driving the SPU IRQ address/enable for
 * ring-slot feedback (below).  SPUCNT transfer-mode bits are
 * saved and restored around every transfer; the IRQ9 enable bit
 * is preserved across transfers.
 *
 * Ring feedback (TRIAL06): the tick-count scheduler is open-loop;
 * if the real tick supply runs even ~1% below the nominal 60Hz
 * (frame drops, busy-skip, timer rate), the refill estimate lags
 * the playhead by a growing amount and, once the lag passes the
 * three-slot ring slack (~0.975s), the playhead re-enters slots
 * that still hold the previous lap's content -- scattered
 * duplication that worsens with playing time.  The SPU IRQ
 * address (0x1f801da4) plus the STATX IRQ9 flag (bit6) give true
 * playhead feedback: arm IRQA at the next slot boundary, poll the
 * flag from the tick, acknowledge by clearing ATTR bit6, refill
 * the completed slot and re-arm at the following boundary
 * (PSXSPX SPU Interrupt: voice reads from the IRQ address trigger
 * it; ATTR bit6 is enable/acknowledge).  Data transfers also
 * trap the IRQ, so IRQA must never point inside the slot being
 * refilled; the resident arms it at the next boundary before
 * writing the completed slot.  The CPU interrupt itself is not
 * used (no handler registration); only the flag is polled, so
 * the native interrupt mask is untouched.
 *
 * Transfer path: CPU writes through SPUDATA by default
 * (RA_SPU_USE_DMA=0).  The DMA4 path is implemented behind the same
 * interface but is NOT verified on hardware/emulator yet; on DMA
 * timeout it falls back to CPU writes of the same bytes (idempotent).
 * Refill returns -1 without writing when a native SPU DMA transfer is
 * busy, so the caller can retry next tick (slot slack is >=0.325s).
 */

struct ra_spu {
    volatile uint16_t *spu; /* 0x1f801c00 */
    volatile uint32_t *dma; /* 0x1f8010c0 */
    uint32_t poll_limit;    /* bounded waits, in register reads */
    uint32_t use_dma;
    uint32_t stat_timeouts;
    uint32_t dma_timeouts;
    uint32_t busy_defers;
};

void ra_spu_init(struct ra_spu *, volatile uint16_t *spu,
                 volatile uint32_t *dma, uint32_t use_dma);

/* Configure one reserved voice for ring playback (no key on). */
void ra_spu_voice_setup(struct ra_spu *, unsigned voice, uint32_t ring_addr,
                        uint16_t pitch, uint16_t vol_left, uint16_t vol_right);
void ra_spu_voice_volume(struct ra_spu *, unsigned voice,
                         uint16_t vol_left, uint16_t vol_right);
/* Rewrite the pitch register only (TRIAL58 reassert against
 * native shadow writes landing on the reserved pair). */
void ra_spu_voice_pitch(struct ra_spu *, unsigned voice, uint16_t pitch);
void ra_spu_key_on(struct ra_spu *, uint32_t voice_mask);
void ra_spu_key_off(struct ra_spu *, uint32_t voice_mask);
/* LSAX: repeat (loop-start) byte address in SPU RAM.  Readable,
 * and hardware copies the block address here on a loop-start
 * flag -- unless LSAX was written since key-on, which latches
 * it.  Diagnostic use only; refill must not depend on it. */
uint32_t ra_spu_repeat_addr(struct ra_spu *, unsigned voice);
void ra_spu_set_repeat_addr(struct ra_spu *, unsigned voice,
                            uint32_t addr);
/* Clear reserved bits in PMON/NON/EON hardware registers. */
void ra_spu_clear_masks(struct ra_spu *, uint32_t voice_mask);
/* Copy bytes (multiple of 16) into SPU RAM.  Returns 0, or -1 if a
 * native transfer is busy and nothing was written (retry later).
 * With wait=1, busy is waited out (bounded) instead of deferring. */
int ra_spu_write(struct ra_spu *, uint32_t spu_addr, const uint8_t *data,
                 uint32_t bytes, int wait);
/* SPU IRQ address feedback.  arm: set IRQA (byte address, 16-byte
 * aligned) and set ATTR bit6.  pending: STATX bit6.  ack: clear
 * ATTR bit6 (acknowledge); the caller re-arms at the next
 * boundary.  irq_addr reads IRQA back (save/restore). */
void ra_spu_irq_arm(struct ra_spu *, uint32_t spu_addr);
int ra_spu_irq_pending(struct ra_spu *);
void ra_spu_irq_ack(struct ra_spu *);
uint32_t ra_spu_irq_addr(struct ra_spu *);
#endif
