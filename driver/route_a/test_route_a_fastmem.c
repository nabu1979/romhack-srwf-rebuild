#include <assert.h>
#include <stdint.h>
#include <string.h>
#define RA_FASTMEM_HOST_TEST
static _Alignas(16) unsigned char arena[2048], reference[2048];
static int forwarded;
#include "route_a_fastmem.c"
int ra_fastmem_ram(const void *p, ra_fm_u32 n) {
    uintptr_t a = (uintptr_t)p, b = (uintptr_t)arena;
    return a >= b && a < b + sizeof arena && n <= b + sizeof arena - a;
}
void *ra_fastmem_memcpy_native(void *d, const void *s, int n) {
    (void)s; (void)n; forwarded++; return d;
}
void *ra_fastmem_memset_native(void *d, int c, int n) {
    (void)c; (void)n; forwarded++; return d;
}
static void reset(void) {
    for (unsigned i = 0; i < sizeof arena; i++)
        arena[i] = reference[i] = (unsigned char)(i * 13 + (i >> 3));
    forwarded = 0;
}
int main(void) {
    for (int offset = -31; offset <= 31; offset++)
        for (unsigned align = 0; align < 4; align++)
            for (int n = 0; n <= 257; n++) {
                unsigned s = 512 + align, d = s + offset;
                reset();
                for (int i = 0; i < n; i++)
                    reference[d + i] = reference[s + i];
                assert(ra_fastmem_memcpy(arena + d, arena + s, n) ==
                       arena + d);
                assert(!forwarded &&
                       !memcmp(arena, reference, sizeof arena));
            }
    for (unsigned align = 0; align < 4; align++)
        for (int n = 0; n <= 257; n++)
            for (int c = -1; c <= 256; c += 257) {
                reset();
                memset(reference + 512 + align, c, n);
                assert(ra_fastmem_memset(arena + 512 + align, c, n) ==
                       (n ? arena + 512 + align : 0));
                assert(!forwarded &&
                       !memcmp(arena, reference, sizeof arena));
            }
    reset();
    assert(ra_fastmem_memcpy(arena, 0, -1) == arena);
    assert(!ra_fastmem_memset(arena, 7, -1));
    assert(!ra_fastmem_memcpy(0, arena, 32) &&
           !ra_fastmem_memset(0, 7, 32) && !forwarded);
    assert(ra_fastmem_memcpy(arena + 2000, arena, 49) == arena + 2000 &&
           forwarded == 1);
    assert(ra_fastmem_memcpy(arena, arena + 2000, 49) == arena &&
           forwarded == 2);
    assert(ra_fastmem_memset(arena + 2000, 7, 49) == arena + 2000 &&
           forwarded == 3);
    reset();
    for (int i = 0; i < 48; i++) reference[2000 + i] = reference[i];
    ra_fastmem_memcpy(arena + 2000, arena, 48);
    assert(!forwarded && !memcmp(arena, reference, sizeof arena));
    reset();
    memset(reference, 255, sizeof reference);
    ra_fastmem_memset(arena, -1, sizeof arena);
    assert(!forwarded && !memcmp(arena, reference, sizeof arena));
    return 0;
}
