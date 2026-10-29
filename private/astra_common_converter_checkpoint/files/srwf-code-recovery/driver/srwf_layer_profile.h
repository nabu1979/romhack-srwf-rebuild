#ifndef SRWF_LAYER_PROFILE_H
#define SRWF_LAYER_PROFILE_H
#include "srwf_layer_stream.h"
#include "srwf_voice_shadow.h"
/* Explicit, immutable, caller-approved profile only. No audio assets or implicit
 * envelope/LFO fitting. Legacy Mio approximation arithmetic, region identity.
 * This is not exact SCSP oscillator/EG/DSP or a generic quality policy. */
struct slp_region {uint8_t program,sample,low,high,tl,pan,direct,velocity;int8_t bias;uint16_t lfo;};
struct slp_keyfit {uint16_t region;uint8_t key;uint16_t adsr1,adsr2;};
struct slp_bend {int16_t word;uint16_t q12;};
struct slp_profile {
 const struct slp_region *regions;const struct slp_keyfit *keys;const struct slp_bend *bends;
 const uint8_t (*velocity)[128];const uint8_t *program_ranges;
 uint32_t region_count,key_count,bend_count;uint16_t velocity_count,program_count;
};
struct slp_channel {uint8_t volume,expression,combined,pan,program;int16_t bend_word;};
struct slp_state {const struct slp_profile *profile;struct slp_channel channels[16];uint16_t master_left,master_right;};
/* Full table validation before publishing; failure leaves output unchanged. */
int slp_init(struct slp_state *,const struct slp_profile *);
/* CC1 returns1: caller must update existing note-local modulation, not channel.
 * Program changes do not reinterpret the saved source bend word.
 * CC0/5/6/98/99 are source diagnostic-only; CC32=0 fixed-bank only;
 * other unsupported controllers fail closed. */
int slp_control(void *,const struct sfl_event *);
int slp_onset_mod(const struct slp_state *,uint16_t region);
/* mod must be the individual voice state; phase is explicit accepted-Mio common
 * oscillator phase. No clock advance or per-voice storage is hidden here. */
int slp_values(const struct slp_state *,const struct sfl_event *,unsigned mod,uint32_t phase,struct svs_values *);
#endif
