#ifndef SRWF_SPU_BACKEND_H
#define SRWF_SPU_BACKEND_H
#include "srwf_bgm_core.h"

/* Explicit SPU-domain values, NOT raw SCSP register values. The sample must
 * already be uploaded, contain valid ADPCM termination/loop flags, and remain
 * reserved throughout playback and release. No upload or engine patch here. */
struct spu_note {
    struct bgm_sample sample;
    uint32_t repeat_address;
    uint16_t left, right, pitch, adsr1, adsr2;
};
struct spu_backend {
    uint32_t owned, active, ram_start, ram_end;
    const struct spu_note *notes;size_t note_count;
    void *context;
    /* Sink must implement serialized 16-bit MMIO with required device timing.
     * Host tests use a recording sink; no real MMIO sink is supplied. */
    void (*write16)(void *,uint32_t address,uint16_t value);
};
int spu_backend_init(struct spu_backend *b,uint32_t owned,uint32_t ram_start,
                      uint32_t ram_end,const struct spu_note *notes,size_t count,
                      void *context,void (*write16)(void *,uint32_t,uint16_t));
struct bgm_backend spu_backend_callbacks(struct spu_backend *b);
int spu_backend_on(void *context,unsigned voice,uint16_t note,const struct bgm_sample *sample);
void spu_backend_off(void *context,unsigned voice);
#endif
