#ifndef SRWF_TRIAL_TABLES_H
#define SRWF_TRIAL_TABLES_H
#include <stdint.h>
/* Data definitions are generated only under private/. No original tables here.
 * Provisional static SPU ADSR is not source-core EG equivalence. */
#define SRWF_TRIAL_REGION_COUNT 21
#define SRWF_TRIAL_KEYFIT_COUNT 125
#define SRWF_TRIAL_PROGRAM_COUNT 12
#define SRWF_TRIAL_BEND_RANGE_COUNT 2
/* reserved LFO word: bit0 wheelgate;1..2 pitchwave;3..4 ampwave;
 * 5..7 ampdepth;8..10 pitchdepth;11..15 frequency. Wave0saw/1square/2triangle/3noise.
 * Source fields only: prototype backend commonphase6.15Hz approximation is NOT
 * unchanged original oscillator behavior. Nonzero trialprofile freq20,pitch4;
 * noise or other active profiles must be rejected by the bounded backend. */
struct srwf_trial_region {uint8_t tl,pan,direct,source_program;int8_t bias;uint8_t bend_range;uint16_t reserved;};
struct srwf_trial_keyfit {uint8_t sample,key;uint16_t adsr1,adsr2,source_pitch;};
extern const struct srwf_trial_region srwf_trial_regions[SRWF_TRIAL_REGION_COUNT];
extern const struct srwf_trial_keyfit srwf_trial_keyfits[SRWF_TRIAL_KEYFIT_COUNT];
extern const uint8_t srwf_trial_vab_program[SRWF_TRIAL_PROGRAM_COUNT][16];
extern const uint8_t srwf_trial_velocity[128];
/* Attenuation normalized to source attenuation(level0); Q14 unity=16384. */
extern const uint16_t srwf_trial_tl_q14[256];
/* Row identifiers, not direct array indices. RatioQ12 unity=4096; value64center.
 * SPU pitch after multiplication must still be checked within1..0x3fff. */
extern const uint8_t srwf_trial_bend_ranges[SRWF_TRIAL_BEND_RANGE_COUNT];
extern const uint16_t srwf_trial_bend_q12[SRWF_TRIAL_BEND_RANGE_COUNT][128];
#endif
