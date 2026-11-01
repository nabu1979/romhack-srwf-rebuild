#include "fresh_ticks.h"
int srft_take(struct srmt_queue *q,uint32_t max_debt,uint32_t *skipped){
 uint32_t posted=q->posted,delta=posted-q->taken;
 *skipped=0;
 if(!delta)return 0;
 if(max_debt&&delta>max_debt){q->taken=posted;*skipped=delta-1;}
 else ++q->taken;
 return 1;
}
