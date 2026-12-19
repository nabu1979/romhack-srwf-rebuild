#ifndef SCSP_LFO_H
#define SCSP_LFO_H
#include <stdint.h>
/* Exact integer LFO arithmetic for the pinned SCSP emulator, not target-audio
 * equivalence. State must be supplied, preserved through key-on, and advanced
 * from an explicit sample clock. No implicit song/note phase reset. */
#define SLFO_ENCODING_VERSION 1u
struct slfo_config {
 uint8_t frequency, pitch_wave, pitch_depth, amp_wave, amp_depth, reset;
};
struct slfo_state { uint8_t counter; uint16_t timer; };
struct slfo_values { int16_t pitch_add; uint16_t amp_attenuation; uint32_t source_step_q14; };
/* Parse the source 16-bit hardware register, not the legacy profile packed word. */
int slfo_decode(uint16_t hardware_word, struct slfo_config *out);
unsigned slfo_period(unsigned frequency);
/* Power-reset model only: not a note-on operation. */
void slfo_power_reset(struct slfo_state *);
/* Constant config over this span. Frequency writes preserve current timer.
 * Zero timer has uint16 semantics: next counter increment in 65536 samples. */
int slfo_advance(struct slfo_state *, const struct slfo_config *, uint32_t samples);
/* Return raw wave/depth values; callers supply the before/after LFSR at the
 * precise source slot. Noise is supported as arithmetic, not guessed state. */
int slfo_pitch_add(const struct slfo_config *, uint8_t counter, uint16_t source_pitch, uint32_t lfsr, int *out);
int slfo_amp(const struct slfo_config *, uint8_t counter, uint32_t lfsr, unsigned *out);
/* One source sample: PLFO before RunLFO, ALFO after RunLFO and one LFSR step.
 * enabled=0 masks depths (CC1 gate); oscillator still advances. */
int slfo_sample(struct slfo_state *, const struct slfo_config *, uint16_t source_pitch, uint32_t lfsr_before, unsigned enabled, struct slfo_values *out);
uint32_t slfo_lfsr_step(uint32_t);
/* Rational resampling/root correction. Returns -1 for invalid arguments,
 * +1 for nonzero-SPU-range failure, 0 on success. Never clamp or drop a note.
 * This quantization is a target mapping, not sample interpolation equivalence. */
int slfo_spu_pitch(uint32_t source_step_q14, uint32_t ratio_numerator, uint32_t ratio_denominator, uint16_t *out);
#endif
