#include <assert.h>
#include <string.h>
typedef unsigned int u32;
typedef unsigned short u16;
static _Alignas(16) unsigned char memory[0x200000];
#define M(a,t) (*(volatile t *)(memory+((a)&0x1fffff)))
static u32 native_call(u32);
#include "f_prologue.c"
static unsigned calls[61],n,stop;
static u32 native_call(u32 a){
 assert(n<61);calls[n++]=a;
 if(a==0x800f104c){
  unsigned t=(M(0x80145614,u32)-0x80160004)/16;
  assert(t<8);
  if(stop==1 && t==2)M(0x80160a28,u32)=1;
  if(stop==2 && t==2)M(0x80160024,u32)++;
 }
 return 0;
}
static void reset(void){
 memset(memory,0,sizeof memory);memset((void*)f_prologue,0,sizeof f_prologue);
 n=stop=0;M(0x80145410,u32)=0x80191abf;M(0x80145618,u32)=0x80160000;
 M(0x80160000,u16)=8;M(0x80160024,u32)=0x8016a40b;
 M(0x80160030,u32)=2;M(0x8014563c,u16)=8;
}
int main(void){
 reset();f_prologue_update();assert(n==61 && f_prologue[1]==5);
 for(unsigned k=0;k<5;k++){
  for(unsigned i=0;i<8;i++)assert(calls[1+k*12+i]==0x800f104c);
  assert(calls[9+k*12]==0x800f0ab0 && calls[10+k*12]==0x800f0464);
  assert(calls[11+k*12]==0x800f0854 && calls[12+k*12]==0x800f0bd0);
 }
 /* Releasing R1, both native skip buttons (held or pressed), unrelated scene,
  * invalid state, altered thread count, pending signal, and ending thread. */
 for(unsigned i=0;i<12;i++){
  reset();
  switch(i){
   case 0:M(0x8014563c,u16)=0;break;
   case 1:M(0x8014563c,u16)|=0x20;break;
   case 2:M(0x8014563c,u16)|=0x800;break;
   case 3:M(0x8014563a,u16)=0x20;break;
   case 4:M(0x8014563a,u16)=0x800;break;
   case 5:M(0x80145410,u32)++;break;
   case 6:M(0x80145618,u32)=0;break;
   case 7:M(0x80145618,u32)=0x80200000;break;
   case 8:M(0x80160000,u16)=16;break;
   case 9:M(0x80160a28,u32)=1;break;
   case 10:M(0x80160024,u32)++;break;
   case 11:M(0x80160030,u32)=1;break;
  }
  f_prologue_update();assert(n==1 && !f_prologue[1]);
 }
 for(unsigned i=1;i<=2;i++){
  reset();stop=i;f_prologue_update();assert(n==13 && f_prologue[1]==1);
  if(i==1)assert(M(0x80160a28,u32)==1); /* Never clear a notification. */
 }
 return 0;
}
