#ifndef SRWF_REBUILD_FAST_STOP_H
#define SRWF_REBUILD_FAST_STOP_H
#include "srwf_layer_native.h"
/* A receipt survives musical tail bookkeeping. It grants no bank-free right.
 * Calls serialized with the original allocator/Flush exclusion. */
void srf_remember(const struct srt_token *);
/* Explicit whole-song Stop only. Never used for musical gate/note-off.
 * Accelerates owned releases; the normal consumed-OFF/ENVX0 guards still
 * decide when the sample bank can be freed. Returns number of changed voices. */
unsigned srf_fast_stop(struct sln_adapter *);
/* Bank-close path only, under native exclusion and a current consumed-OFF
 * certificate. Covers silent native assignments outside custom note receipts. */
unsigned srf_retire_silent_locked(const struct svl_context *,struct svs_adapter *,
 struct sov_masks,unsigned bank,unsigned voice);
struct srf_fade {
 uint32_t mask,session;unsigned master_left,master_right;
 uint16_t left[24],right[24];uint64_t epoch[24];
};
/* Caller holds native exclusion across capture, native ramp and apply.
 * Only still-owned released receipts; no per-frame oscillator work. */
void srf_fade_capture(struct snv_binding *,unsigned,unsigned,struct srf_fade *);
void srf_fade_apply(struct snv_binding *,unsigned,unsigned,const struct srf_fade *);
#endif
