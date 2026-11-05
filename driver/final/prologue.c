typedef unsigned int u32; typedef unsigned short u16;
#define M(a,t) (*(volatile t *)(a))
static u32 native_call(u32 a){return ((u32(*)(void))a)();}
/* Only the new-game prologue's local VM/visual time advances faster. The
 * original callback owns rendering, input sampling, task removal and signals.
 * Hook its last visual update, after the first ordinary logical step. */
volatile u32 f_prologue[2]; /* callback visits, extra logical updates */
void f_prologue_update(void){
 u32 budget=5,i,p;
 native_call(0x800f5754u);
 ++f_prologue[0];
 while(budget--){
  p=M(0x801479ecu,u32);
  if(M(0x80147900u,u32)!=0x80191f9eu ||
     p<0x80000000u || p>0x801ff000u ||
     M(p,u16)!=8 || M(p+0xa28u,u32) ||
     M(p+36u,u32)!=0x8016a651u || M(p+48u,u32)!=2 ||
     ((M(0x80153b5cu,u16)&0x828u)|
      (M(0x80153b5au,u16)&0x820u))!=8u) break;
  /* The skip thread must still be waiting for START/Circle. Once it leaves
   * that wait, fade/cleanup proceeds at its native pace even with R1 held. */
  for(i=0;i<8;i++){
   M(0x801479e0u,u32)=p+4u+i*16u;
   native_call(0x800f5c58u);
  }
  native_call(0x800f5634u);
  native_call(0x800f4fe8u);
  native_call(0x800f53d8u);
  native_call(0x800f5754u);
  ++f_prologue[1];
 }
}
