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
#endif
