#ifndef SRWF_SOURCE_METADATA_H
#define SRWF_SOURCE_METADATA_H
#include <stdint.h>
#include "source_pitch.h"
#include "srwf_layer_profile.h"
#define SLM_FIXED_SOURCE_TRAJECTORY 1u
/* Fixed 16-byte sidecar per profile region. Original driver tables are separate
 * verified build inputs. Flags do not override source control state. */
struct slm_region {
 uint32_t ratio_numerator,ratio_denominator;
 uint16_t hardware_lfo,fixed_spu_pitch;
 int8_t fine_units;
 uint8_t unity_key,fixed_key,flags;
};
struct slm_input {uint32_t ratio_numerator,ratio_denominator;uint16_t source_pitch,hardware_lfo;};
/* Check sidecar/compiled profile agreement and fixed-trajectory admission.
 * A disabled-depth proof may already have lowered profile depths to zero;
 * this routine validates that same effective metadata, not arbitrary CC input. */
int slm_validate(const struct slm_region *,const struct slp_region *);
/* Pure pitch-input computation, prior to native allocation and again when
 * controls change. Fixed-source variants require their exact key and zero bend.
 * Failure leaves out unchanged. No oscillator time or hardware operation. */
int slm_source(const struct srp_tables *,const struct slm_region *,unsigned key,int bend_units,struct slm_input *);
#endif
