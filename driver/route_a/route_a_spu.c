#include "route_a_spu.h"

/* Halfword indices from SPU base 0x1f801c00: (addr - base) / 2.
 * (2026-12-12 fix: these were +0x80 halfwords = +256 bytes, so
 * KON/KOF/masks/transfer all hit 0x1f801e88.. instead of
 * 0x1f801d88.. and the stream never keyed on.  The host mock
 * shared the wrong indices, so host tests passed.) */
#define R_KON_LO 0x0c4u   /* 0x1f801d88 */
#define R_KOF_LO 0x0c6u   /* 0x1f801d8c */
#define R_PMON_LO 0x0c8u  /* 0x1f801d90 */
#define R_NON_LO 0x0cau   /* 0x1f801d94 */
#define R_EON_LO 0x0ccu   /* 0x1f801d98 */
#define R_IRQA 0x0d2u     /* 0x1f801da4 */
#define R_TADDR 0x0d3u    /* 0x1f801da6 */
#define R_TDATA 0x0d4u    /* 0x1f801da8 */
#define R_SPUCNT 0x0d5u   /* 0x1f801daa */
#define R_SPUSTAT 0x0d7u  /* 0x1f801dae */
/* Word indices from DMA base 0x1f8010c0. */
#define D_MADR 0u
#define D_BCR 1u
#define D_CHCR 2u
#define D_DPCR 12u /* 0x1f8010f0 */

#define SPUCNT_MODE_MASK 0x0030u
#define SPUCNT_MODE_MANUAL 0x0010u /* transfer mode 1: CPU write */
#define SPUCNT_MODE_DMA_WR 0x0020u /* transfer mode 2: DMA write */
#define SPUSTAT_BUSY 0x0400u       /* bit10, unverified; bounded poll */
#define SPUCNT_IRQ9 0x0040u        /* ATTR bit6: enable/acknowledge */
#define SPUSTAT_IRQ9 0x0040u       /* STATX bit6: IRQ9 flag */
#define DMA_CHCR_START 0x01000000u
#define DMA_CHCR_SPU_WRITE 0x01000201u /* unverified on hardware */

void ra_spu_init(struct ra_spu *s, volatile uint16_t *spu,
                 volatile uint32_t *dma, uint32_t use_dma)
{
    s->spu = spu;
    s->dma = dma;
    s->poll_limit = 100000u;
    s->use_dma = use_dma;
    s->stat_timeouts = 0;
    s->dma_timeouts = 0;
    s->busy_defers = 0;
}

void ra_spu_voice_setup(struct ra_spu *s, unsigned voice, uint32_t ring_addr,
                        uint16_t pitch, uint16_t vol_left, uint16_t vol_right)
{
    volatile uint16_t *v = s->spu + voice * 8u;
    v[0] = vol_left;
    v[1] = vol_right;
    v[2] = pitch;
    v[3] = (uint16_t)(ring_addr >> 3);
    /* Instant attack, maximum sustain, fastest release.
     * ADSR2 release shift is bits 4-0: the old 0x001f was the
     * SLOWEST release, so after key-off (volume zeroed) the
     * envelope stayed up and any later volume write for the
     * pending cue resurrected the freed ring as a 1.3s repeat
     * behind the next screen, persisting over SS/PS flips
     * (TRIAL52 user report, reproduced in capture). */
    v[4] = 0x00ffu; /* ADSR1 */
    v[5] = 0x0000u; /* ADSR2: release shift 0 */
    v[7] = (uint16_t)(ring_addr >> 3); /* repeat = ring start */
}

void ra_spu_voice_volume(struct ra_spu *s, unsigned voice,
                         uint16_t vol_left, uint16_t vol_right)
{
    volatile uint16_t *v = s->spu + voice * 8u;
    v[0] = vol_left;
    v[1] = vol_right;
}

void ra_spu_voice_pitch(struct ra_spu *s, unsigned voice, uint16_t pitch)
{
    s->spu[voice * 8u + 2u] = pitch;
}

static void key_bits(struct ra_spu *s, unsigned reg_lo, uint32_t mask)
{
    /* Write-only registers: single-mask writes, never read/modify. */
    if (mask & 0xffffu) s->spu[reg_lo] = (uint16_t)mask;
    if (mask & 0xff0000u) s->spu[reg_lo + 1u] = (uint16_t)(mask >> 16);
}

void ra_spu_key_on(struct ra_spu *s, uint32_t voice_mask)
{
    key_bits(s, R_KON_LO, voice_mask);
}

void ra_spu_key_off(struct ra_spu *s, uint32_t voice_mask)
{
    key_bits(s, R_KOF_LO, voice_mask);
}

uint32_t ra_spu_repeat_addr(struct ra_spu *s, unsigned voice)
{
    /* LSAX is voice register +14 (halfword 7), NOT +12: +12 is
     * ENVX, the envelope level. */
    return (uint32_t)s->spu[voice * 8u + 7u] << 3;
}

void ra_spu_set_repeat_addr(struct ra_spu *s, unsigned voice,
                            uint32_t addr)
{
    s->spu[voice * 8u + 7u] = (uint16_t)(addr >> 3);
}

void ra_spu_clear_masks(struct ra_spu *s, uint32_t voice_mask)
{
    unsigned base;
    for (base = R_PMON_LO; base <= R_EON_LO; base += 2u) {
        s->spu[base] =
            (uint16_t)(s->spu[base] & ~(uint16_t)voice_mask);
        s->spu[base + 1u] =
            (uint16_t)(s->spu[base + 1u] & ~(uint16_t)(voice_mask >> 16));
    }
}

static int dma_busy(struct ra_spu *s)
{
    return (s->dma[D_CHCR] & DMA_CHCR_START) != 0;
}

static void wait_stat(struct ra_spu *s)
{
    uint32_t i;
    for (i = 0; i < s->poll_limit; i++)
        if (!(s->spu[R_SPUSTAT] & SPUSTAT_BUSY)) return;
    s->stat_timeouts++;
}

static void cpu_write(struct ra_spu *s, uint32_t spu_addr,
                      const uint8_t *data, uint32_t bytes)
{
    uint16_t saved = s->spu[R_SPUCNT];
    uint32_t i;
    s->spu[R_TADDR] = (uint16_t)(spu_addr >> 3);
    s->spu[R_SPUCNT] =
        (uint16_t)((saved & ~SPUCNT_MODE_MASK) | SPUCNT_MODE_MANUAL);
    for (i = 0; i < bytes; i += 2u)
        s->spu[R_TDATA] = (uint16_t)(data[i] | ((uint16_t)data[i + 1u] << 8));
    wait_stat(s);
    s->spu[R_SPUCNT] = saved;
}

static int dma_write(struct ra_spu *s, uint32_t spu_addr,
                     const uint8_t *data, uint32_t bytes)
{
    uint16_t saved = s->spu[R_SPUCNT];
    uint32_t i;
    if (bytes % 64u) return -1; /* BCR block granularity below */
    s->spu[R_TADDR] = (uint16_t)(spu_addr >> 3);
    s->spu[R_SPUCNT] =
        (uint16_t)((saved & ~SPUCNT_MODE_MASK) | SPUCNT_MODE_DMA_WR);
    s->dma[D_DPCR] |= (1u << 19); /* enable DMA4, keep priorities */
    s->dma[D_MADR] = (uint32_t)(uintptr_t)data & 0x001fffffu;
    s->dma[D_BCR] = ((bytes / 64u) << 16) | 16u; /* 16-word blocks */
    s->dma[D_CHCR] = DMA_CHCR_SPU_WRITE;
    for (i = 0; i < s->poll_limit; i++) {
        if (!dma_busy(s)) {
            wait_stat(s);
            s->spu[R_SPUCNT] = saved;
            return 0;
        }
    }
    s->dma[D_CHCR] = 0; /* abort; caller rewrites by CPU */
    s->dma_timeouts++;
    s->spu[R_SPUCNT] = saved;
    return -1;
}

int ra_spu_write(struct ra_spu *s, uint32_t spu_addr, const uint8_t *data,
                 uint32_t bytes, int wait)
{
    uint32_t i;
    if (!bytes || (bytes & 15u) || (spu_addr & 15u) ||
        spu_addr >= 512u * 1024u || bytes > 512u * 1024u - spu_addr)
        return -1;
    if (dma_busy(s)) {
        if (!wait) {
            s->busy_defers++;
            return -1;
        }
        for (i = 0; i < s->poll_limit && dma_busy(s); i++) {
        }
        if (dma_busy(s)) {
            s->busy_defers++;
            return -1;
        }
    }
    if (s->use_dma && dma_write(s, spu_addr, data, bytes) == 0) return 0;
    cpu_write(s, spu_addr, data, bytes);
    return 0;
}

void ra_spu_irq_arm(struct ra_spu *s, uint32_t spu_addr)
{
    s->spu[R_IRQA] = (uint16_t)(spu_addr >> 3);
    s->spu[R_SPUCNT] = (uint16_t)(s->spu[R_SPUCNT] | SPUCNT_IRQ9);
}

int ra_spu_irq_pending(struct ra_spu *s)
{
    return (s->spu[R_SPUSTAT] & SPUSTAT_IRQ9) != 0;
}

void ra_spu_irq_ack(struct ra_spu *s)
{
    s->spu[R_SPUCNT] = (uint16_t)(s->spu[R_SPUCNT] & ~SPUCNT_IRQ9);
}

uint32_t ra_spu_irq_addr(struct ra_spu *s)
{
    return (uint32_t)s->spu[R_IRQA] << 3;
}
