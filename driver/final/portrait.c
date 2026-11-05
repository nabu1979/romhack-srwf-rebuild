typedef unsigned int u32; typedef unsigned char u8;
#define M(a,t) (*(volatile t *)(a))
static u32 native_call(u32 a){return ((u32(*)(void))a)();}
/* Story dialogue may request an already visible face with record=0. The
 * shared CD staging buffer is not that face's storage after the first draw.
 * Retain its native sprites/VRAM; do not decode whatever now occupies staging.
 * Every entry to the native request routine invalidates the one-shot receipt.
 * No changes to fresh loads, closed windows, 0xffff or non-dialogue renderers.
 * Included by f_skip_probe.c; original GP remains invariant.
 */
volatile u32 f_portrait[4]; /* reuse window+1, requests, retained, forwarded */
#ifdef HOST_TEST
extern u32 portrait_request_native(u32,u32,u32,u32,u32);
extern void portrait_show_native(u32);
#else
__attribute__((naked)) u32 portrait_request_native(u32 a,u32 b,u32 c,u32 d,u32 e){
 __asm__ volatile(".set noreorder\n"
                  "addiu $sp, $sp, -56\n"
                  "sw $s0, 24($sp)\n"
                  "j 0x80076104\n"
                  "nop\n");
}
static void portrait_show_native(u32 window){((void(*)(u32))0x80072d60u)(window);}
#endif
u32 f_portrait_request(u32 mode,u32 window,u32 record,u32 variant,u32 text){
 u32 reuse=(mode==2 && window<2 && record==0 &&
            (M(0x80147974u+window,u8)&1u));
 u32 result;
 f_portrait[0]=0;f_portrait[1]++;
 result=portrait_request_native(mode,window,record,variant,text);
 if(reuse)f_portrait[0]=window+1;
 return result;
}
u32 f_portrait_finish(void){
 u32 window,flags=0,receipt=f_portrait[0];
 f_portrait[0]=0;
 for(window=0;window<2;window++){
  flags=M(0x80147974u+window,u8);
  if(flags&2u)break;
 }
 if(window<2 && receipt==window+1 && (flags&7u)==3u){
  f_portrait[2]++;
  if(flags&0x20u)portrait_show_native(window+4);
  return 0x6001u;
 }
 f_portrait[3]++;
 return native_call(0x8006cb58u);
}
