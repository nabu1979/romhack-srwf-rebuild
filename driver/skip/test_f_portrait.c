#include <assert.h>
#include <string.h>
#define HOST_TEST
typedef unsigned int u32;
typedef unsigned char u8;
static u8 memory[0x200000];
#define M(a,t) (*(volatile t *)(memory+((a)&0x1fffff)))
static u32 native_call(u32);
#include "f_portrait.c"
static u32 loads,finishes,shown,arguments[5];
u32 portrait_request_native(u32 mode,u32 window,u32 record,u32 variant,u32 text){
 arguments[0]=mode;arguments[1]=window;arguments[2]=record;arguments[3]=variant;arguments[4]=text;
 for(u32 i=0;i<2;i++)M(0x801454a8+i,u8)&=0xd9;
 if(window<2){
  if(!record && !(M(0x801454a8+window,u8)&1u))mode=1;
  if(record!=0xffff && (mode==1 || record)){loads++;M(0x801454a8+window,u8)|=4;}
  M(0x801454a8+window,u8)|=0x23;
 }
 return 0xa1234567;
}
static u32 native_call(u32 address){assert(address==0x8006a090);finishes++;return 0x6001;}
void portrait_show_native(u32 window){shown=window;}
static void reset(void){memset(memory,0,sizeof memory);memset((void*)f_portrait,0,sizeof f_portrait);loads=finishes=shown=0;}
int main(void){
 reset();M(0x801454a9,u8)=0x27;
 assert(f_portrait_request(2,1,0,0,0x801ffef0)==0xa1234567);
 assert(arguments[4]==0x801ffef0 && !loads);
 assert(f_portrait_finish()==0x6001 && shown==5 && finishes==0 && f_portrait[2]==1);
 /* A receipt is consumed once, and every subsequent request invalidates it. */
 f_portrait_finish();assert(finishes==1);
 f_portrait_request(2,1,0,0,0);f_portrait_request(2,0,85,2,17);
 assert(loads==1 && arguments[2]==85 && arguments[3]==2);
 f_portrait_finish();assert(finishes==2);
 /* Closed record-zero windows and explicit sentinel requests are not reuse. */
 reset();f_portrait_request(2,1,0,0,0);f_portrait_finish();assert(loads==1 && finishes==1 && !shown);
 reset();M(0x801454a9,u8)=1;f_portrait_request(2,1,0xffff,0,0);f_portrait_finish();assert(!loads && finishes==1);
 /* If another owner marks a fresh load or a different pending window, defer
    to native handling rather than applying the earlier reuse receipt. */
 reset();M(0x801454a9,u8)=1;f_portrait_request(2,1,0,0,0);M(0x801454a9,u8)|=4;f_portrait_finish();assert(finishes==1 && !shown);
 reset();M(0x801454a9,u8)=1;f_portrait_request(2,1,0,0,0);M(0x801454a8,u8)=3;f_portrait_finish();assert(finishes==1 && !shown);
 return 0;
}
