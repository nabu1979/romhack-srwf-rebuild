#ifndef SRWF_REBUILD_VOICE_SINGLE_H
#define SRWF_REBUILD_VOICE_SINGLE_H
#include "srwf_voice_lease.h"
/* Caller holds the original engine exclusion. Like svl_prepare for count=1,
 * but tokens[1..23] are deliberately untouched and must not be inspected.
 * Initialize batch.state=0 before first use. Commit still uses svl_commit. */
int srv_prepare_one(const struct svl_context *,struct svl_batch *,uint64_t,unsigned);
#endif
