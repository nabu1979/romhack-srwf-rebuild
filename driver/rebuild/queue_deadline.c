#include "queue_deadline.h"
int srq_wait(struct srq_gate*g,int pending,uint32_t frame,uint32_t limit){
 if(!g||!limit||limit>=0x80000000u)return 0;
 if(!pending){g->armed=g->expired=0;return 0;}
 if(!g->armed){g->since=frame;g->armed=1;g->expired=0;}
 if(!g->expired&&frame-g->since>=limit){g->expired=1;if(g->expirations!=UINT32_MAX)++g->expirations;}
 return !g->expired;
}
