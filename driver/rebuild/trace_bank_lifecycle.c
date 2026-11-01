/* Private fixed-state diagnosis, never part of a release image.
 * Capture bounded native lifecycle calls without changing their results. */
#include <stdint.h>
typedef uint32_t u32;
volatile u32 bank_trace_count, bank_trace_dropped;
volatile u32 bank_trace_rows[64][28];
static u32 word(u32 a) { return *(volatile u32 *)(uintptr_t)a; }
static void snapshot(volatile u32 *r) {
    r[0]=word(0x8012eba4u);
    for (u32 i=0;i<4;i++) r[1+i]=word(0x801512a8u+4*i);
    r[5]=word(0x8015130cu); r[6]=word(0x801511ecu);
    r[7]=word(0x8057eec0u); r[8]=word(0x8057eed8u);
    r[9]=*(volatile uint16_t *)(uintptr_t)0x80151300u;
}
static volatile u32 *begin(u32 kind,u32 a,u32 b,u32 c,u32 caller) {
    u32 i=bank_trace_count;
    if(i>=64){++bank_trace_dropped;return 0;}
    bank_trace_count=i+1;
    volatile u32 *r=bank_trace_rows[i];
    r[0]=kind;r[1]=caller;r[2]=a;r[3]=b;r[4]=c;
    snapshot(r+8);return r;
}
static void end(volatile u32 *r,u32 result){if(r){r[5]=result;snapshot(r+18);r[6]=1;}}
u32 bank_init(u32 a){
    volatile u32*r=begin(1,a,0,0,(u32)(uintptr_t)__builtin_return_address(0));
    u32 rc=((u32(*)(u32))0x8070f000u)(a);end(r,rc);return rc;
}
u32 bank_open(u32 a,u32 b){
    volatile u32*r=begin(2,a,b,0,(u32)(uintptr_t)__builtin_return_address(0));
    u32 rc=((u32(*)(u32,u32))0x8070f010u)(a,b);end(r,rc);return rc;
}
u32 bank_close(u32 a){
    volatile u32*r=begin(3,a,0,0,(u32)(uintptr_t)__builtin_return_address(0));
    u32 rc=((u32(*)(u32))0x8070f020u)(a);end(r,rc);return rc;
}
u32 bank_open_callback(u32 a,u32 b,u32 c){
    volatile u32*r=begin(4,a,b,c,(u32)(uintptr_t)__builtin_return_address(0));
    u32 rc=((u32(*)(u32,u32,u32))0x8070f030u)(a,b,c);end(r,rc);return rc;
}
