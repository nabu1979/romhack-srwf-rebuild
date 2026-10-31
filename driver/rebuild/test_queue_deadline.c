#include "queue_deadline.h"
#include <assert.h>
int main(void){struct srq_gate g={0};unsigned i;
 assert(!srq_wait(&g,0,10,120));assert(srq_wait(&g,1,20,120));
 assert(srq_wait(&g,1,139,120));assert(!srq_wait(&g,1,140,120));
 for(i=141;i<1000;i++)assert(!srq_wait(&g,1,i,120));assert(g.expirations==1);
 assert(!srq_wait(&g,0,1000,120));assert(srq_wait(&g,1,UINT32_MAX-60,120));
 assert(srq_wait(&g,1,58,120));assert(!srq_wait(&g,1,59,120));assert(g.expirations==2);return 0;
}
