#ifndef SRWF_RELEASE_TAIL_H
#define SRWF_RELEASE_TAIL_H
#include "srwf_owned_voice.h"
/* ISOLATED safety extension, NOT installed in production. Same verified CPU
 * critical section must cover capture/check/write AND original allocator.
 * Every new assignment/KON must pass observed allocator; engine reset/session
 * replacement must invalidate contexts. Unknown raw KON/restores are excluded.
 * Exact native record snapshot deliberately rejects benign age bookkeeping too.
 * This is permission to update a still-unreassigned tail, NOT proof it sounds,
 * nor permission to free sample memory. No ADSR/MMIO/record/mask update on apply.
 * Contexts and backing memory must stay alive at the same addresses throughout.
 */
struct srt_token {
 const struct svl_context *context;
 const struct svs_adapter *adapter;
 const uint8_t *records,*shadow,*dirty,*kon;
 uint64_t epoch;
 uint32_t session,note;
 uint8_t voice,valid,record[54];
};
/* Prevalidate current live token, queue normal own-bit stop, capture post-stop
 * epoch and record atomically. Successful old token is invalidated as before.
 * Output must not alias engine state. Invalid input leaves output unchanged.
 */
int srt_stop_capture_locked(struct svl_context *,struct svs_adapter *,
                           struct sov_masks,struct svl_token,struct srt_token *);
/* Return 1 only under all bounded guards; no writes. */
int srt_owned_locked(const struct svl_context *,const struct svs_adapter *,
                     struct sov_masks,const struct srt_token *);
/* Update only shadow left/right/pitch and OR dirty 0x05. Stale => no writes.
 * Do not pass ADSR: identical ADSR writes may reset envelope progression.
 */
int srt_apply_locked(struct svl_context *,struct svs_adapter *,struct sov_masks,
                     const struct srt_token *,uint16_t left,uint16_t right,uint16_t pitch);
#endif
