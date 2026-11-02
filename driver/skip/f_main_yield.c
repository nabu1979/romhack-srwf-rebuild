/* Cooperative audio at native VSync waits AND polling queries. Never run the
 * score from an IRQ or with native exclusion held. The original BGM pump is
 * still authoritative for loading/bank lifetime; this hook only drains its
 * existing bounded score queue. One extra drain per VSync prevents busy polls
 * from becoming unbounded catch-up loops. */
#include "f_bgm_binding.h"
volatile u32 f_main_yield[5]; /* served, exclusion guards, max debt, busy, frame */
#ifdef HOST_TEST
extern int main_wait_native(int);
extern int main_wait_enter(void);
extern void main_wait_leave(void),main_wait_drain(void);
#else
__attribute__((naked)) int main_wait_native(int mode){
 __asm__ volatile(".set noreorder\n"
                  "lui $v0, 0x8013\n"
                  "lw $v0, -9620($v0)\n"
                  "j 0x80102924\n"
                  "nop\n");
}
static int main_wait_enter(void){return ((int(*)(void))F_BGM_ENTER)();}
static void main_wait_leave(void){((void(*)(void))F_BGM_LEAVE)();}
static void main_wait_drain(void){((void(*)(void))F_BGM_DRAIN)();}
#endif
int f_main_wait(int mode){
 u32 frame=M(0x8012eba4u,u32);
 if(!f_main_yield[3] && frame!=f_main_yield[4] &&
    M(F_BGM_STATUS+0x1cu,u32)==0x101u){
  int cookie=main_wait_enter();
  if(cookie==1){
   u32 debt=M(F_BGM_MAIN_TICKS,u32)-M(F_BGM_MAIN_TICKS+4,u32);
   f_main_yield[3]=1;f_main_yield[4]=frame;
   if(debt>f_main_yield[2])f_main_yield[2]=debt;
   main_wait_leave();
   ++f_main_yield[0];main_wait_drain();
   f_main_yield[3]=0;
  }else ++f_main_yield[1];
 }
 return main_wait_native(mode);
}
