#ifndef SRWF_SOURCE_PITCH_H
#define SRWF_SOURCE_PITCH_H
#include <stdint.h>
/* Source tables are extracted from the user's verified driver at build time;
 * no original table bytes are embedded in authored source. */
struct srp_tables {const uint8_t *packed_octave;const uint8_t *fns;uint16_t packed_count,fns_count;};
/* Signed bend/fine are 1/256 semitone units. Source invalid-table selection
 * fails without modifying output. Source range13 means24 semitones. */
int srp_word(unsigned value,unsigned range,int16_t*out);
int srp_register(const struct srp_tables*,unsigned key,unsigned unity,int fine_units,int bend_units,uint16_t*out);
#endif
