/* Bounded read-only sampling at the existing native tick-post callsite. */
#include <stdint.h>
typedef uint32_t u;
volatile u pc_count,pc_rows[1800][8];
static u word(u a){return *(volatile u *)(uintptr_t)a;}
void trace_post(void *q){
 u n=pc_count,epc,pcb,tcb=0,pc=0;
 __asm__ volatile("mfc0 %0, $14\n nop\n":"=r"(epc));
 pcb=word(0x80000108u);
 if((pcb&0xdfe00000u)==0x80000000u){
  tcb=word(pcb);
  if((tcb&0xdfe00000u)==0x80000000u && (tcb&0x1fffffu)<0x1fff00u)pc=word(tcb+0x88u);
 }
 if(n<1800){
  volatile u*r=pc_rows[n];
  r[0]=word(0x8012eba4u);r[1]=epc;r[2]=pc;
  r[3]=word(0x8057db40u)-word(0x8057db44u);
  r[4]=word(0x8057a734u);r[5]=word(0x8012efd8u);
  r[6]=word(0x80145410u);r[7]=word(0x8057a73cu);pc_count=n+1;
 }
 ((void(*)(void*))0x8021bb50u)(q);
}
