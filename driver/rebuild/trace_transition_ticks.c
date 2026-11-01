typedef unsigned int u32;
struct queue {volatile u32 posted,taken,peak;};
volatile u32 count,mode,coalesced;
#ifdef SRWF_CLOCK_DELEGATE
volatile u32 delegate;
#endif
volatile u32 rows[2048][8];
int take(struct queue *q){
 u32 posted=q->posted,taken=q->taken,delta=posted-taken;
 volatile u32 *s=(volatile u32*)0x8057a720u;
 if(delta && count<2048){
  volatile u32 *r=rows[count++];
  r[0]=*(volatile u32*)0x8012eba4u;r[1]=posted;r[2]=taken;
  r[3]=s[5];r[4]=s[1];r[5]=s[2];r[6]=s[7];r[7]=*(volatile u32*)0x8012efd8u;
 }
#ifdef SRWF_CLOCK_DELEGATE
 if(delegate){
  int ready=((int(*)(struct queue*))delegate)(q);
  if(ready)coalesced+=(q->taken-taken)-1;
  return ready;
 }
#endif
 if(mode && delta>mode){
  u32 stale=delta-1,ticks=s[0];
  coalesced+=stale;s[2]+=735u*stale;
  s[0]=(stale>0xffffffffu-ticks)?0xffffffffu:ticks+stale;
  q->taken=posted;return 1;
 }
 return ((int(*)(struct queue*))0x8021bb90u)(q);
}
