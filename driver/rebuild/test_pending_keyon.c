#include "pending_keyon.h"
#include <assert.h>
static volatile uint32_t reserved,pending;
static uint32_t expected;
static int32_t result;
static unsigned calls,mode;
static int32_t native(uint16_t o,uint16_t v,uint16_t p,uint16_t k,uint16_t vel,uint16_t pan){
 assert(o==0&&v==1&&p==14&&k==72&&vel==127&&pan==64);
 ++calls;
 assert(reserved==expected);
 if(mode==1&&calls==1){expected=2;return -1;}
 /* Native success may post a fresh KON; do not undo that output. */
 pending|=8;
 return result;
}
int main(void){
 reserved=0x80000002u;pending=0xff800005u;expected=0x80800007u;result=8;
 assert(srpk_keyon(&reserved,&pending,native,0,1,14,72,127,64)==8);
 assert(reserved==0x80000002u&&pending==0xff80000du);
 expected=0x8080000fu;result=-1;
 assert(srpk_keyon(&reserved,&pending,native,0,1,14,72,127,64)==-1);
 assert(reserved==0x80000002u);
 pending=0;expected=reserved;result=0;
 assert(srpk_keyon(&reserved,&pending,native,0,1,14,72,127,64)==0);
 assert(reserved==0x80000002u&&pending==8);
 reserved=2;pending=0;expected=6;calls=0;mode=1;result=8;
 assert(srpk_keyon_active(&reserved,&pending,4,native,0,1,14,72,127,64)==8);
 assert(calls==2&&reserved==2&&pending==8&&srpk_status.fallbacks==1&&srpk_status.recovered==1);
 /* A failed callback that posted KON must not be called again. */
 reserved=2;pending=0;expected=6;calls=0;mode=0;result=-1;
 assert(srpk_keyon_active(&reserved,&pending,4,native,0,1,14,72,127,64)==-1);
 assert(calls==1&&reserved==2&&pending==8);return 0;
}
