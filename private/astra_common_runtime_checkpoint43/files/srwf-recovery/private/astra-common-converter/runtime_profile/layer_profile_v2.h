#ifndef SRWF_LAYER_PROFILE_V2_H
#define SRWF_LAYER_PROFILE_V2_H
#include "srwf_layer_profile.h"
/* Separate opt-in calculator; reuses the immutable legacy ABI, not its fixed
 * common LFO approximation. No oscillator clock, allocator or MMIO operations.
 * Caller keeps the profile/tables immutable while a state refers to them. */
int slp2_init(struct slp_state *,const struct slp_profile *);
/* Same source control contract as slp_control: out-of-range program retains
 * previous selection; CC1 returns1 for existing note-local modulation only. */
int slp2_control(void *,const struct sfl_event *);
int slp2_onset_mod(const struct slp_state *,uint16_t region);
/* spu_pitch is the FINAL supplied target register after source bend/PLFO and
 * sample-ratio compensation (1..0x3fff). It is NOT multiplied by bend again.
 * source_amp_attenuation is caller-resolved ALFO attenuation (0..254), after
 * the individual note's modulation gate. No LFO metadata or e->pitch guessing.
 * Event identity/keyfit and all gain state are validated. Failure does not
 * modify out. Success preserves existing velocity/TL/direct/pan/master/ADSR
 * arithmetic. Admission is not source/PS sound or native integration approval. */
int slp2_values(const struct slp_state *,const struct sfl_event *,unsigned spu_pitch,unsigned source_amp_attenuation,struct svs_values *);
#endif
