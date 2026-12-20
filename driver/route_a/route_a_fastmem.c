/* F-only fastmem: word-based replacements for F's BIOS
 * memcpy/memset veneers, ported unchanged in semantics from
 * the old F build's driver/skip/f_fastmem.c.
 *
 * Replace only F's BIOS memcpy/memset veneers. Fast paths are
 * restricted to cached original RAM, with the BIOS's signed
 * length and return conventions. No audio dispatch here: these
 * routines may run inside partial transactions. Forward
 * copying, including overlapping buffers, matches the bytewise
 * BIOS.
 *
 * The veneers live in the F executable at 0x8010ec1c (memcpy,
 * BIOS A0/42) and 0x8010ec2c (memset, BIOS A0/43); the boot
 * builder patches them to jump here only for target f with
 * --fastmem. Copies or clears touching anything outside the
 * cached original 2MiB RAM fall back to the BIOS routines, so
 * the resident / expansion-RAM behaviour is unchanged.
 */
typedef unsigned int ra_fm_u32;
typedef unsigned char ra_fm_u8;
typedef ra_fm_u32 ra_fm_alias_word __attribute__((__may_alias__));
#ifdef RA_FASTMEM_HOST_TEST
extern void *ra_fastmem_memcpy_native(void *, const void *, int);
extern void *ra_fastmem_memset_native(void *, int, int);
extern int ra_fastmem_ram(const void *, ra_fm_u32);
#else
__attribute__((naked)) void *ra_fastmem_memcpy_native(void *d,
        const void *s, int n) {
    __asm__ volatile(".set noreorder\naddiu $t2,$zero,160\n"
                     "jr $t2\naddiu $t1,$zero,42\nnop\n");
}
__attribute__((naked)) void *ra_fastmem_memset_native(void *d,
        int c, int n) {
    __asm__ volatile(".set noreorder\naddiu $t2,$zero,160\n"
                     "jr $t2\naddiu $t1,$zero,43\nnop\n");
}
static int ra_fastmem_ram(const void *p, ra_fm_u32 n) {
    ra_fm_u32 a = (ra_fm_u32)p;
    return a >= 0x80000000u && a < 0x80200000u &&
           n <= 0x80200000u - a;
}
#endif
void *ra_fastmem_memcpy(void *destination, const void *source,
                        int length) {
    ra_fm_u8 *d = destination;
    const ra_fm_u8 *s = source;
    ra_fm_u32 n;
    if (!destination) return destination;
    if (length <= 0) return destination;
    n = (ra_fm_u32)length;
    if (!ra_fastmem_ram(d, n) || !ra_fastmem_ram(s, n))
        return ra_fastmem_memcpy_native(d, s, length);
    if ((((__UINTPTR_TYPE__)d ^ (__UINTPTR_TYPE__)s) & 3u) == 0) {
        while (n && ((__UINTPTR_TYPE__)d & 3u)) { *d++ = *s++; --n; }
        while (n >= 16) {
            /* Separate load/store pairs preserve forward
             * overlap with distance 4/8/12. */
            ((ra_fm_alias_word *)d)[0] = ((const ra_fm_alias_word *)s)[0];
            ((ra_fm_alias_word *)d)[1] = ((const ra_fm_alias_word *)s)[1];
            ((ra_fm_alias_word *)d)[2] = ((const ra_fm_alias_word *)s)[2];
            ((ra_fm_alias_word *)d)[3] = ((const ra_fm_alias_word *)s)[3];
            d += 16; s += 16; n -= 16;
        }
        while (n >= 4) {
            *(ra_fm_alias_word *)d = *(const ra_fm_alias_word *)s;
            d += 4; s += 4; n -= 4;
        }
    }
    while (n--) *d++ = *s++;
    return destination;
}
void *ra_fastmem_memset(void *destination, int value, int length) {
    ra_fm_u8 *d = destination;
    ra_fm_u32 n, v;
    if (!destination || length <= 0) return (void *)0;
    n = (ra_fm_u32)length;
    if (!ra_fastmem_ram(d, n))
        return ra_fastmem_memset_native(d, value, length);
    v = (ra_fm_u8)value; v |= v << 8; v |= v << 16;
    while (n && ((__UINTPTR_TYPE__)d & 3u)) { *d++ = (ra_fm_u8)value; --n; }
    while (n >= 16) {
        ((ra_fm_alias_word *)d)[0] = v;
        ((ra_fm_alias_word *)d)[1] = v;
        ((ra_fm_alias_word *)d)[2] = v;
        ((ra_fm_alias_word *)d)[3] = v;
        d += 16; n -= 16;
    }
    while (n >= 4) { *(ra_fm_alias_word *)d = v; d += 4; n -= 4; }
    while (n--) *d++ = (ra_fm_u8)value;
    return destination;
}
