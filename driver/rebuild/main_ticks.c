#include "main_ticks.h"
void srmt_post(struct srmt_queue*q){uint32_t pending; q->posted++;pending=q->posted-q->taken;if(pending>q->max_pending)q->max_pending=pending;}
int srmt_take(struct srmt_queue*q){if(q->posted==q->taken)return 0;q->taken++;return 1;}
