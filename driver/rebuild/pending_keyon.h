#ifndef SRWF_PENDING_KEYON_H
#define SRWF_PENDING_KEYON_H
#include <stdint.h>
typedef int32_t (*srpk_native_fn)(uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t);
/* Caller holds the existing native exclusion. Reserve only until this call
 * returns; original Flush and unrelated native/SE callers keep their policy. */
int32_t srpk_keyon(volatile uint32_t *,volatile uint32_t *,srpk_native_fn,
                  uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t);
#endif
