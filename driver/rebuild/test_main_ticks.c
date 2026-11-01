#include "main_ticks.h"
#include <assert.h>
int main(void){struct srmt_queue q={0};unsigned i;
 assert(!srmt_take(&q));for(i=0;i<17;i++){srmt_post(&q);}
 for(i=0;i<4;i++){assert(srmt_take(&q));}assert(q.posted-q.taken==13);
 srmt_post(&q);for(i=0;i<14;i++){assert(srmt_take(&q));}assert(!srmt_take(&q));assert(q.max_pending==17);
 q.posted=q.taken=UINT32_MAX-1;q.max_pending=0;
 for(i=0;i<3;i++){srmt_post(&q);}assert(q.posted==1&&q.max_pending==3);
 for(i=0;i<3;i++){assert(srmt_take(&q));}assert(!srmt_take(&q)&&q.taken==1);return 0;
}
