/* Freestanding helpers the MIPS-I link needs: struct assignment in
 * the ring model lowers to memcpy, and its 64-bit modulo to
 * __umoddi3.  Implemented with 32-bit ops only so no further
 * libcalls are generated. */
#include <stddef.h>
#include <stdint.h>

void *memcpy(void *dst, const void *src, size_t n)
{
    uint8_t *d = dst;
    const uint8_t *s = src;
    while (n--) *d++ = *s++;
    return dst;
}

void *memset(void *dst, int c, size_t n)
{
    uint8_t *d = dst;
    while (n--) *d++ = (uint8_t)c;
    return dst;
}

uint64_t __umoddi3(uint64_t a, uint64_t b)
{
    uint32_t ah = (uint32_t)(a >> 32), al = (uint32_t)a;
    uint32_t bh = (uint32_t)(b >> 32), bl = (uint32_t)b;
    uint32_t rh = 0, rl = 0;
    int i;
    if (!bh && !bl) return 0; /* model never divides by zero */
    for (i = 63; i >= 0; i--) {
        uint32_t bit = i >= 32 ? (ah >> (i - 32)) & 1u : (al >> i) & 1u;
        uint32_t carry = rl >> 31;
        rl = (rl << 1) | bit;
        rh = (rh << 1) | carry;
        if (rh > bh || (rh == bh && rl >= bl)) {
            uint32_t borrow = rl < bl ? 1u : 0u;
            rl -= bl;
            rh -= bh + borrow;
        }
    }
    return ((uint64_t)rh << 32) | rl;
}
