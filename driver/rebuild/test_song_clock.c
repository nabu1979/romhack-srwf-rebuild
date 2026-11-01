#include "song_clock.h"
#include "fresh_ticks.h"
#include <assert.h>
int main(void){
 struct srmt_queue q={0},old={0};struct srsc_start s={0};
 uint32_t skipped,i,j,score=0,old_score=0;
 /* The first callback of a new Play must not replay 117 pre-start tickets. */
 srsc_bound(&s,1,0);q.posted=117;
 assert(srsc_take(&q,&s,&skipped)&&skipped==116&&q.taken==117);
 /* Five-tick service gaps repeat during a playing song. The old threshold
  * discards four ticks each time, even though the song did not change. */
 for(i=0;i<60;i++){
  q.posted+=5;old.posted+=5;
  for(j=0;j<4;j++)if(srsc_take(&q,&s,&skipped)){assert(!skipped);score++;}
  while(srsc_take(&q,&s,&skipped)){assert(!skipped);score++;}
  while(srft_take(&old,4,&skipped))old_score++;
 }
 assert(score==300&&old_score==60);
 /* A large same-song stall also retains every ticket; the caller keeps its
  * original bounded work budget rather than adding an unbounded drain here. */
 q.posted+=117;
 for(i=0;i<4;i++)assert(srsc_take(&q,&s,&skipped)&&!skipped);
 assert(q.posted-q.taken==113);
 /* Failed binds and unbind calls cannot discard that debt. */
 srsc_bound(&s,1,-1);srsc_bound(&s,0,0);
 assert(srsc_take(&q,&s,&skipped)&&!skipped);
 /* Restarting the same record is a fresh Play, too. */
 srsc_bound(&s,1,0);assert(srsc_take(&q,&s,&skipped)&&skipped==111);
 assert(!srsc_take(&q,&s,&skipped)&&!skipped);
 /* An empty first poll keeps the start receipt; unsigned wrap is supported. */
 q.posted=q.taken=0xfffffffeu;srsc_bound(&s,1,0);
 assert(!srsc_take(&q,&s,&skipped)&&s.pending);
 q.posted+=6;assert(srsc_take(&q,&s,&skipped)&&skipped==5&&q.taken==4);
 q.posted+=5;
 for(i=0;i<5;i++)assert(srsc_take(&q,&s,&skipped)&&!skipped);
 return 0;
}
