/* Isolated candidate arithmetic test, NOT integrated production code.
 * DSP2 is approximated by a proved-unsaturated scalar gain plus original dry
 * matrix. Caller supplies explicit routing coefficients; EON is never touched.
 * Compute BEFORE the ordinary small gain is truncated to zero/one units.
 */
#include <stdint.h>
#define Q16_MAX_COEFFICIENT UINT32_C(22860000)
int dsp2_linear_matrix_probe(unsigned tl, unsigned amp,
                            uint32_t left_q16, uint32_t right_q16,
                            unsigned master_left, unsigned master_right,
                            uint16_t out[2]) {
    uint32_t attenuation, mantissa, denominator, left, right;
    if (!out || tl > 255 || amp > 254 || master_left > 127 || master_right > 127 ||
        left_q16 > Q16_MAX_COEFFICIENT || right_q16 > Q16_MAX_COEFFICIENT) return -1;
    attenuation = tl * 4 + amp;
    if (attenuation > 1023) attenuation = 1023;
    mantissa = (attenuation & 63) ^ 127;
    denominator = UINT32_C(127) << ((attenuation >> 6) + 2);
    /* 127 * 22,860,000 + denominator/2 < 2^32 in this bounded API. */
    left = (mantissa * left_q16 + denominator / 2) / denominator;
    right = (mantissa * right_q16 + denominator / 2) / denominator;
    /* Reject a profile outside headroom contract. Never silently clamp. */
    if (left > 0x3fff || right > 0x3fff) return -2;
    left = left * master_left / 127;
    right = right * master_right / 127;
    out[0] = (uint16_t)left;
    out[1] = (uint16_t)right;
    return 0;
}
