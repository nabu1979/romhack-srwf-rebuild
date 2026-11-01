#include "fresh_ticks.h"
#include <assert.h>
/* Model physical time separately from audible score callbacks. In particular,
 * a new song must not consume the 117 stale tickets seen in the game trace. */
int main(void){
 struct srmt_queue q={0};uint32_t skipped,physical=0,score=0,i;
 assert(!srft_take(&q,4,&skipped)&&skipped==0);
 q.posted=117;
 assert(srft_take(&q,4,&skipped)&&skipped==116);
 physical+=skipped+1;score++;
 assert(physical==117&&score==1&&q.taken==q.posted);
 assert(!srft_take(&q,4,&skipped)&&skipped==0);
 /* Ordinary scheduling jitter retains every tick and the original tempo. */
 for(i=1;i<=4;i++){
  unsigned j;q.posted+=i;
  for(j=0;j<i;j++){assert(srft_take(&q,4,&skipped)&&skipped==0);physical++;score++;}
  assert(!srft_take(&q,4,&skipped));
 }
 assert(physical==127&&score==11);
 q.posted=q.taken=0xfffffffeu;q.posted+=6;
 assert(srft_take(&q,4,&skipped)&&skipped==5&&q.taken==4);
 /* Legacy mode is explicitly available for the matched control. */
 q.posted+=117;
 for(i=0;i<117;i++)assert(srft_take(&q,0,&skipped)&&skipped==0);
 assert(!srft_take(&q,0,&skipped));
 return 0;
}
