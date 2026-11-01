
#include <stdint.h>
typedef uint32_t u;
volatile u count, rows[128][40];
static u get(u a){if(a<0x80000000u||a>0x807ffffcu)return 0;volatile uint8_t*p=(volatile uint8_t*)a;return p[0]|((u)p[1]<<8)|((u)p[2]<<16)|((u)p[3]<<24);}
static volatile u* begin(u kind,u a,u b,u c,u d,u e,u f,u g,u h,u i){u n=count++;volatile u*r=rows[n<128?n:127];r[0]=kind;r[1]=get(0x8012eba4);r[2]=a;r[3]=b;r[4]=c;r[5]=d;r[6]=e;r[7]=f;r[8]=g;r[9]=h;r[10]=i;r[11]=get(0x80149708);r[12]=get(0x8014971c);for(u k=0;k<8;k++)r[13+k]=get(b+4*k);r[21]=get(0x801c0000);r[22]=get(0x801d0000);return r;}
static void end(volatile u*r,u rc,u a){r[23]=rc;r[24]=get(0x8012eba4);r[25]=get(0x80149708);r[26]=get(0x8014971c);for(u k=0;k<10;k++)r[27+k]=get(a+4*k);}
u face(u a,u b,u c,u d,u e){volatile u*r=begin(1,a,b,c,d,e,0,0,0,0);r[37]=(u)(uintptr_t)__builtin_return_address(0);u rc=((u(*)(u,u,u,u,u))0x8070f000u)(a,b,c,d,e);end(r,rc,0);return rc;}
u decode(u a,u b,u c,u d,u e,u f,u g,u h,u i){volatile u*r=begin(2,a,b,c,d,e,f,g,h,i);u rc=((u(*)(u,u,u,u,u,u,u,u,u))0x8070f010u)(a,b,c,d,e,f,g,h,i);end(r,rc,a);return rc;}
u copy(u a,u b,u c){volatile u*r=0;if(a>=0x801b0000u&&a<0x801d0000u){r=begin(3,a,b,c,0,0,0,0,0,0);r[37]=(u)(uintptr_t)__builtin_return_address(0);}u rc=((u(*)(u,u,u))0x8070f020u)(a,b,c);if(r)end(r,rc,a);return rc;}
u request(u a,u b,u c,u d,u e){volatile u*r=begin(4,a,b,c,d,e,0,0,0,0);r[37]=(u)(uintptr_t)__builtin_return_address(0);u rc=((u(*)(u,u,u,u,u))0x8070f030u)(a,b,c,d,e);end(r,rc,0);return rc;}
