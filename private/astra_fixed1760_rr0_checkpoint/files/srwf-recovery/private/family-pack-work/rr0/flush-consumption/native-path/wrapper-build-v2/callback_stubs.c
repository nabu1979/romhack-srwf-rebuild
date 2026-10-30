
#include <stdint.h>
volatile uint32_t callback_log[32];
#define SMASH() __asm__ volatile( \
".set push\n\t.set noat\n\tli $1,0xA101A101\n\tli $2,0xA202A202\n\tli $3,0xA303A303\n\t" \
"li $4,0xA404A404\n\tli $5,0xA505A505\n\tli $6,0xA606A606\n\tli $7,0xA707A707\n\t" \
"li $8,0xA808A808\n\tli $9,0xA909A909\n\tli $10,0xAA10AA10\n\tli $11,0xAB11AB11\n\t" \
"li $12,0xAC12AC12\n\tli $13,0xAD13AD13\n\tli $14,0xAE14AE14\n\tli $15,0xAF15AF15\n\t" \
"li $24,0xB824B824\n\tli $25,0xB925B925\n\tli $28,0xBC28BC28\n\t.set pop\n\t" \
: : : "$1","$2","$3","$4","$5","$6","$7","$8","$9","$10","$11","$12","$13","$14","$15","$24","$25","$28");
static uint32_t sp(void){uint32_t r;__asm__ volatile("move %0,$sp":"=r"(r));return r;}
void rra_wrap_enter(void){callback_log[0]++;callback_log[1]=sp()&7;SMASH();}
void rra_wrap_emit(unsigned kind,uint32_t mask){uint32_t n=callback_log[2]++;callback_log[3+n*3]=kind;callback_log[4+n*3]=mask;callback_log[5+n*3]=sp()&7;SMASH();}
void rra_wrap_leave(void){callback_log[12]++;callback_log[13]=sp()&7;SMASH();}
