#include "song_clock.h"
void srsc_bound(struct srsc_start *s,int bound,int result){
 if(bound && result==0)s->pending=1;
}
int srsc_take(struct srmt_queue *q,struct srsc_start *s,uint32_t *skipped){
 uint32_t posted=q->posted,delta=posted-q->taken;
 *skipped=0;
 if(!delta)return 0;
 if(s->pending){s->pending=0;q->taken=posted;*skipped=delta-1;}
 else ++q->taken;
 return 1;
}
