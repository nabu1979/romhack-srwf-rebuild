#ifndef SRWF_MAIN_TICKS_H
#define SRWF_MAIN_TICKS_H
#include <stdint.h>
struct srmt_queue {volatile uint32_t posted,taken,max_pending;};
/* post: native IRQ only. take: MAIN with native interrupt exclusion held. */
void srmt_post(struct srmt_queue *q);
int srmt_take(struct srmt_queue *q);
#endif
