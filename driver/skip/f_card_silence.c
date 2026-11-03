/* SAVE_CLOCK01/MOVIE01 ABI. Native synchronous card operations keep their
 * original arguments/results. Silence only custom-owned BGM, never SE/XA. */
typedef unsigned int u32;
typedef unsigned char u8;
#define W(a) (*(volatile u32 *)(a))
#define B(a) (*(volatile u8 *)(a))
volatile u32 f_card_silence[8]; /* save, dir, pause, resume, error, debt, lease, generation */
static int enter(void){return ((int(*)(void))0x802114c0u)();}
static void leave(int c){if(c==1)((void(*)(void))0x802114f0u)();}
static u32 begin(int unbind){
 u32 flags=0;int c=enter();
 if(B(0x8057bd4du) && !B(0x8057bd4eu) && !B(0x8057bd4fu)){
  flags=1u|(B(0x8057d415u)?2u:0u);
  if(!(flags&2u)){
   /* Existing ownership-checked release accelerator, before ordinary Pause's
    * key-offs. Do not let a long ADSR release sustain across the card wait. */
   ((unsigned(*)(void*))0x8021ad5cu)((void*)0x8057c438u);
   if(((int(*)(int))0x8020f9f4u)(1)){++f_card_silence[4];flags=0;}
   else ++f_card_silence[2];
  }
  if(unbind)((int(*)(int))0x8020f600u)(0);
 }
 leave(c);return flags;
}
static void finish(u32 flags,int unbind){
 int c=enter();
 if(unbind){
  u32 n=W(0x8057f150u)-W(0x8057f154u),ticks=W(0x8057bd30u);
  W(0x8057f154u)+=n;f_card_silence[5]+=n;
  if(B(0x8057bd4cu)){
   W(0x8057bd38u)+=735u*n;
   W(0x8057bd30u)=n>0xffffffffu-ticks?0xffffffffu:ticks+n;
  }
 }
 if(flags&1u){
  int rc=0;
  if(!(flags&2u)){rc=((int(*)(int))0x8020f9f4u)(0);if(!rc)++f_card_silence[3];}
  if(!rc && unbind)rc=((int(*)(int))0x8020f600u)(1);
  if(rc)++f_card_silence[4];
 }
 leave(c);
}
int f_save_silent(void){
 u32 flags=begin(1);int rc;++f_card_silence[0];
 rc=((int(*)(void))0x805cc840u)();finish(flags,1);return rc;
}
__attribute__((naked)) int f_directory_native(int port,int slot){
 __asm__ volatile(".set noreorder\naddiu $sp,$sp,-64\nmove $a2,$a0\nj 0x80056500\nnop\n");
}
int f_directory_silent(int port,int slot){
 u32 flags=begin(1);int rc;++f_card_silence[1];
 rc=f_directory_native(port,slot);finish(flags,1);return rc;
}
void f_card_step_silent(void){
 u32 state=W(0x80145354u);
 if(state==1 || state==3){
  if(!f_card_silence[6]){
   u32 flags=begin(0);
   if(flags==1){f_card_silence[6]=1;f_card_silence[7]=W(0x8057c120u);}
  }
 }else if(f_card_silence[6]){
  /* A replaced/stopped song must never be resumed by an old card lease. */
  if(W(0x8057c120u)==f_card_silence[7] && B(0x8057bd4du) && B(0x8057d415u))finish(1,0);
  f_card_silence[6]=0;
 }
 ((void(*)(void))0x805c0000u)();
}
