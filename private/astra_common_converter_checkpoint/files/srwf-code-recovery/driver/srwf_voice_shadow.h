#ifndef SRWF_VOICE_SHADOW_H
#define SRWF_VOICE_SHADOW_H
#include <stdint.h>
/* Memory-layout staging adapter, not a game hook. Caller supplies exclusive
 * critical-section access to actual engine memory, if ever integrated.
 * No MMIO, allocator calls or ownership discovery. */
struct svs_lease {uint32_t note;uint16_t owner,vab,program,key;uint8_t valid;};
struct svs_adapter {uint8_t *records,*shadow,*dirty;uint32_t generation;struct svs_lease leases[24];};
struct svs_values {uint16_t left,right,pitch,adsr1,adsr2;};
int svs_init(struct svs_adapter *,uint8_t *records,uint32_t record_bytes,
             uint8_t *shadow,uint32_t shadow_bytes,uint8_t *dirty,uint32_t dirty_bytes);
/* Invalidate software leases only. Caller must separately retire audio BEFORE
 * starting a replacement generation. No ownership is granted by this call. */
int svs_generation(struct svs_adapter *,uint32_t generation);
/* Call only immediately after original allocator's single-voice KeyOn result.
 * Replacing a lease invalidates the older opaque note ID on that voice. */
int svs_claim(struct svs_adapter *,uint32_t generation,unsigned voice,uint32_t note,
              uint16_t owner,uint16_t vab,uint16_t program,uint16_t key);
int svs_owned(const struct svs_adapter *,uint32_t generation,unsigned voice,uint32_t note);
int svs_apply(struct svs_adapter *,uint32_t generation,unsigned voice,uint32_t note,struct svs_values);
#endif
