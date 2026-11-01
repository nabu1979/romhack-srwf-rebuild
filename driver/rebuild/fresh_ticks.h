#ifndef SRWF_FRESH_TICKS_H
#define SRWF_FRESH_TICKS_H
#include "main_ticks.h"
/* MAIN only, with the same exclusion required by srmt_take. A short debt is
 * replayed normally. An expired debt permits one score callback now; the caller
 * advances only its physical clock by *skipped before that callback. No score
 * events are discarded: the score waits during the missed service interval. */
int srft_take(struct srmt_queue *,uint32_t max_debt,uint32_t *skipped);
#endif
