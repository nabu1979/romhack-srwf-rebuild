#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../generation-guard/rr0_bank_generations.c"
struct fixture {unsigned irq,leaves,closes,reads,syncs,drain_after,close_bad,qual;uint16_t now,hw[256];uint8_t ram[0x40000];struct svl_context ep;};
static struct fixture f;
static unsigned cases;
static void w16(uint32_t a,uint16_t n){unsigned i=a-0x80120000u;assert(i+1<sizeof f.ram);f.ram[i]=(uint8_t)n;f.ram[i+1]=(uint8_t)(n>>8);}
static void w32(uint32_t a,uint32_t n){w16(a,(uint16_t)n);w16(a+2,(uint16_t)(n>>16));}
static void hw(uint32_t a,uint32_t x){f.hw[(a-0x1f801c00u)/2]=(uint16_t)x;f.hw[(a-0x1f801c00u)/2+1]=(uint16_t)(x>>16);}
static uint16_t read16(void *o,uint32_t a){(void)o;++f.reads;
 if(a>=0x1f801c00u&&a<0x1f801e00u){if(a==0x1f801d9cu||a==0x1f801d9eu){++f.syncs;if(f.syncs>=f.drain_after){hw(0x1f801d88u,0);hw(0x1f801d8cu,0);}}return f.hw[(a-0x1f801c00u)/2];}
 {unsigned i=a-0x80120000u;assert(i+1<sizeof f.ram);return f.ram[i]|((uint16_t)f.ram[i+1]<<8);}}
static uint32_t read32(void *o,uint32_t a){uint32_t l=read16(o,a);return l|((uint32_t)read16(o,a+2)<<16);}
static struct rrn_stamp tm(void *o){struct rrn_stamp s={13,f.now,(uint8_t)f.qual,RRN_TIMER2_CPU_MAX};(void)o;return s;}
static int lock(void *o){unsigned old=f.irq;(void)o;f.irq=0;return(int)old;}
static void unlock(void *o){(void)o;assert(!f.irq);f.irq=1;++f.leaves;}
static void close_native(void *o,int b){unsigned a=0x801512a8u+(unsigned)b;uint16_t x;(void)o;assert(!f.irq);++f.closes;if(f.close_bad)return;x=read16(0,a&~1u);x&=(uint16_t)~(255u<<((a&1u)*8));w16(a&~1u,x);w16(0x80151300u,(uint16_t)(read16(0,0x80151300u)-1));}
static void loaded(unsigned b){unsigned a=0x801512a8u+b;w16(a&~1u,(uint16_t)(read16(0,a&~1u)|(1u<<((a&1u)*8))));w32(0x80151308u+4*b,0x1000u+0x200*b);w32(0x801511e8u+4*b,0x80600000u+0x100*b);w16(0x80151300u,(uint16_t)(read16(0,0x80151300u)+1));}
static void reset(void){struct rbg_io x={0,read16,read32,tm,lock,unlock,close_native};
 memset(&f,0,sizeof f);memset(reassigned,0,sizeof reassigned);memset(&rbg_diagnostics,0,sizeof rbg_diagnostics);memset(rbg_banks,0,sizeof rbg_banks);memset(on_serial,0,sizeof on_serial);memset(off_serial,0,sizeof off_serial);memset(off_epoch,0,sizeof off_epoch);memset(&rbg_flush_state,0,sizeof rbg_flush_state);f.irq=1;f.qual=1;f.now=1;w32(0x8012cfdcu,0x1f801c00u);w32(0x8012d010u,1);f.hw[(0x1f801daau-0x1f801c00u)/2]=0x8000;assert(!rbg_bind(&f.ep,x));assert(rbg_bind(&f.ep,x)==-1);++cases;}
static void voice(unsigned b,unsigned v){f.ep.slots[v].epoch=1;w16(RECORDS+54*v+16,5);w16(RECORDS+54*v+24,(uint16_t)b);rbg_observe_foreign(b,v);}
static void produce(uint32_t on,uint32_t off){rbg_flush_enter();rbg_flush_emit(0,off);hw(0x1f801d8cu,off);rbg_flush_emit(1,on);hw(0x1f801d88u,on);rbg_flush_leave();assert(f.irq);assert(rbg_flush_state.budget<=4096);}
static void prepare(void){reset();loaded(1);voice(1,3);produce(1u<<3,0);produce(0,1u<<3);}
static void aged(void){f.now=(uint16_t)(f.now+8000);rbg_tail_service();assert(!f.closes);}
static void pending(void){assert(rbg_pending()&(1u<<1));assert(!f.closes);assert(byte(0x801512a9u)==1);++cases;}
int main(void){
#define V 3
#define B (1u<<V)
#define Q() rbg_reassigned_quiet_locked(V,1)
#define AGE() (f.now=(uint16_t)(f.now+8000))
prepare(); f.ep.slots[V].epoch=2; assert(!Q()); produce(B,0); assert(!Q()); produce(0,B); assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(B,B); assert(!Q()); AGE(); assert(!Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); w16(RECORDS+54*V,1); AGE(); assert(!Q()); w16(RECORDS+54*V,0); assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); w16(RECORDS+54*V+16,9); AGE(); assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); w16(RECORDS+54*V+24,9); AGE(); assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); f.qual=0; AGE(); assert(!Q()); f.qual=1; assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); assert(!Q()); f.now=65535; assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); f.now=65000; assert(!Q()); f.now=100; assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); hw(0x1f801c0cu+16*V,1); AGE(); assert(!Q()); hw(0x1f801c0cu+16*V,0); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); rbg_diagnostics.producer_fault=1; AGE(); assert(!Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); w16(0x80150a80u,B); AGE(); assert(!Q()); w16(0x80150a80u,0); assert(!Q()); AGE(); assert(Q());
prepare(); f.ep.slots[V].epoch=2; produce(0,B); assert(!Q()); f.ep.slots[V].epoch=3; AGE(); assert(!Q()); produce(0,B); assert(!Q()); AGE(); assert(Q());
printf("PASS adversarial quiet proof: epoch, same-flush, rearm, identity, clock, ENVX, fault, pending\n");return 0;}
