typedef unsigned int u32;
struct Row {u32 before_post,before_take,after_post,after_take;int result;};
volatile struct Row rows[8];volatile u32 calls;
int f_write_probe(void){
 volatile u32*q=(volatile u32*)0x8057f150u;
 u32 slot=calls&7;int result;
 rows[slot].before_post=q[0];rows[slot].before_take=q[1];
 result=((int(*)(void))0x8006a880u)();
 rows[slot].after_post=q[0];rows[slot].after_take=q[1];rows[slot].result=result;++calls;
 /* The save boundary includes preceding synchronous card checks. Discard
  * accumulated score debt once here; preserve the original save result and
  * advance physical time. Never clamp ordinary playing-song ticks. */
 {int enabled=((int(*)(void))0x802114c0u)();
  if(q[1]==rows[slot].before_take){
   u32 skipped=q[0]-q[1];
   volatile u32*status=(volatile u32*)0x8057bd30u;
   q[1]+=skipped;
   if(*((volatile unsigned char*)status+28)){
    status[2]+=735u*skipped;
    status[0]=skipped>0xffffffffu-status[0]?0xffffffffu:status[0]+skipped;
   }
  }
  if(enabled==1)((void(*)(void))0x802114f0u)();
 }
 return result;
}
