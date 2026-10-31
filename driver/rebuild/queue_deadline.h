#ifndef SRWF_REBUILD_QUEUE_DEADLINE_H
#define SRWF_REBUILD_QUEUE_DEADLINE_H
#include <stdint.h>
struct srq_gate {uint32_t since,expirations;uint8_t armed,expired;};
/* Resource ownership is unchanged. Once a wait expires, return 0 so the
 * original worker can take its existing allocation-failure path. It must NOT
 * interpret this as permission to free/reuse a retained bank. No implicit retry
 * while the same pending condition remains set. Frame differences wrap. */
int srq_wait(struct srq_gate *,int pending,uint32_t frame,uint32_t limit);
#endif
