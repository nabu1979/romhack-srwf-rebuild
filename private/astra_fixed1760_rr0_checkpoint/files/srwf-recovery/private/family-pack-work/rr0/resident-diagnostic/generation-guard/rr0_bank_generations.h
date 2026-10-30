#ifndef SRWF_RR0_BANK_GENERATIONS_H
#define SRWF_RR0_BANK_GENERATIONS_H
#include <stdint.h>
#include "srwf_voice_lease.h"
#include "rr0_natural.h"
#define RBG_BANKS 16u
#define RBG_VOICES 24u
#define RBG_POLL_LIMIT 4096u
struct rbg_io {
 void *opaque;
 uint16_t (*read16)(void *,uint32_t);
 uint32_t (*read32)(void *,uint32_t);
 struct rrn_stamp (*stamp)(void *);
 int (*enter)(void *);
 void (*leave)(void *);
 void (*native_close)(void *,int);
};
struct rbg_status {
 uint32_t pending_mask,poison_mask,flush_serial,polls,free_calls,completed,faults;
 uint32_t generation[RBG_BANKS],historical_mask[RBG_BANKS];
 uint8_t bound,producer_fault;
};
/* Cold once, before any observed allocation/Flush. No rebind/reset API. */
int rbg_bind(const struct svl_context *,struct rbg_io);
void rbg_observe_foreign(unsigned vab,unsigned voice);
/* mask0 means unknown physical set, conservatively all24. */
void rbg_poison_all(uint32_t mask);
int rbg_poisoned(unsigned vab);
void rbg_flush_enter(void);
/* Called BEFORE forwarding original helper. kind0 predains old hardware KON;
 * shared4096 poll budget covers predrain and final consumption. */
void rbg_flush_emit(unsigned kind,uint32_t mask);
void rbg_flush_leave(void);
/* MAIN only; caller routes RRD-held bank to its stricter existing guard first.
 * 1=intercepted/pending/complete, 0=invalid or unloaded original passthrough. */
int rbg_close_or_defer(int vab);
void rbg_tail_service(void); /* observations only, NEVER allocator */
void rbg_main_service(void); /* MAIN only, exact native allocator callback */
uint32_t rbg_pending(void);
const struct rbg_status *rbg_status(void);
#endif
