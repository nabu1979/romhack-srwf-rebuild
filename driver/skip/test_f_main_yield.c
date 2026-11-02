#include <assert.h>
#include <string.h>
#define HOST_TEST
typedef unsigned int u32;
static unsigned char memory[0x800000];
#define M(a,t) (*(volatile t *)(memory+((a)&0x7fffff)))
#include "f_main_yield.c"
static int enabled,leaves,drains,queries,last_mode,recurse;
int main_wait_native(int mode){queries++;last_mode=mode;return mode ^ 0x123456;}
int main_wait_enter(void){int before=enabled;enabled=0;return before;}
void main_wait_leave(void){assert(!enabled);enabled=1;leaves++;}
void main_wait_drain(void){
 assert(enabled);drains++;
 if(recurse){M(0x8012eba4,u32)++;f_main_wait(-1);}
 u32 posted=M(F_BGM_MAIN_TICKS,u32),taken=M(F_BGM_MAIN_TICKS+4,u32);
 for(int i=0;i<4 && taken!=posted;i++)taken++;
 M(F_BGM_MAIN_TICKS+4,u32)=taken;
}
int main(void){
 memset(memory,0,sizeof memory);enabled=1;
 M(0x8012eba4,u32)=10;M(F_BGM_STATUS+0x1c,u32)=0x101;
 M(F_BGM_MAIN_TICKS,u32)=20;M(F_BGM_MAIN_TICKS+4,u32)=10;
 assert(f_main_wait(-1)==(-1 ^ 0x123456));
 assert(drains==1 && leaves==1 && last_mode==-1 && M(F_BGM_MAIN_TICKS+4,u32)==14);
 for(int i=0;i<100;i++)f_main_wait(-1);
 assert(drains==1 && leaves==1); /* Poll frequency cannot multiply budget. */
 M(0x8012eba4,u32)++;enabled=0;f_main_wait(0);
 assert(!enabled && drains==1 && leaves==1); /* IRQ/excluded caller untouched. */
 enabled=1;f_main_wait(0);assert(drains==2 && enabled);
 M(0x8012eba4,u32)++;M(F_BGM_STATUS+0x1c,u32)=0x10101;f_main_wait(1);
 assert(drains==2); /* Runtime busy; no recursive score. */
 M(F_BGM_STATUS+0x1c,u32)=0x1000101;f_main_wait(1);assert(drains==2);
 M(F_BGM_STATUS+0x1c,u32)=1;f_main_wait(1);assert(drains==2);
 M(F_BGM_STATUS+0x1c,u32)=0x101;recurse=1;f_main_wait(3);
 assert(drains==3 && !f_main_yield[3] && last_mode==3);
 recurse=0;M(0x8012eba4,u32)=0xffffffffu;f_main_wait(-1);
 M(0x8012eba4,u32)=0;f_main_wait(-1);assert(drains==5);
 assert(M(F_BGM_MAIN_TICKS+4,u32)==20 && f_main_yield[2]==10);
 assert(queries==110);return 0;
}
