#ifndef SRWF_LFO_RUNTIME_H
#define SRWF_LFO_RUNTIME_H
#include <stdint.h>
#include "scsp_lfo.h"
#define SLR_VOICES 24
struct slr_identity {uint64_t epoch;uint32_t generation,note;};
struct slr_voice {
 struct slfo_state oscillator;struct slfo_config config;
 struct slr_identity identity;uint32_t at_sample;uint8_t active;
};
struct slr_pool {struct slr_voice voices[SLR_VOICES];uint8_t initialized;};
struct slr_values {uint16_t spu_pitch,source_amp_attenuation;int16_t source_pitch_add;uint32_t source_step_q14;};
/* Explicit initial state policy. These are supplied oscillator states/configs,
 * not an assertion of original SS physical slot history. KeyOn never calls it. */
int slr_init(struct slr_pool*,uint32_t at_sample,const struct slfo_state[SLR_VOICES],const uint16_t hardware_lfo[SLR_VOICES]);
/* Native successful allocation/lease owner supplies identity. Advances old
 * config before applying a new config; counter/timer survive note replacement.
 * Reusing the same or an older epoch for a new note is refused. */
int slr_claim(struct slr_pool*,unsigned voice,struct slr_identity,uint32_t at_sample,uint16_t hardware_lfo);
/* Pure source state/target pitch calculation. No SPU/shadow/allocator write.
 * Caller must revalidate its native lease before applying the returned value.
 * mod_enabled masks depth, never oscillator clock. Repeated queries at the
 * same sample produce identical values and do not double-advance RunLFO. */
int slr_evaluate(struct slr_pool*,unsigned voice,struct slr_identity,uint32_t at_sample,uint16_t source_pitch,unsigned mod_enabled,uint32_t ratio_numerator,uint32_t ratio_denominator,struct slr_values*);
/* Mark own identity inactive, preserving oscillator/config history. Stale
 * note/epoch/generation writes do not retire a new owner. */
int slr_retire(struct slr_pool*,unsigned voice,struct slr_identity,uint32_t at_sample);
/* Exact next square PLFO counter edge for fixed config. UINT32_MAX means no
 * enabled square edge (or reset held). Merely predicting an edge does not
 * arrange a timer/Flush or prove target audio quality. */
int slr_next_square_edge(struct slr_pool*,unsigned voice,struct slr_identity,uint32_t at_sample,unsigned mod_enabled,uint32_t*out_samples);
#endif
