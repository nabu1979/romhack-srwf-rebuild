/* Synthetic dependency failure: no game or MMIO timing claim. */
#define main original_fixture_main
#include "bank_fixture.c"
#undef main
static void progress(void) {
 unsigned i;
 for(i=0;i<100;i++){f.now=(uint16_t)(f.now+8000);rbg_tail_service();rbg_main_service();}
}
int main(void) {
 /* Control: normal quiet bank closes through the same service calls. */
 prepare();rbg_close_or_defer(1);progress();
 assert(f.closes==1 && rbg_pending()==0);
 /* One failed native close, then restore the dependency to healthy. */
 prepare();rbg_close_or_defer(1);f.close_bad=1;progress();
 assert(f.closes==1 && rbg_banks[1].failed);
 f.close_bad=0;progress();
 assert(f.closes==1 && rbg_pending()==2 && rbg_banks[1].failed);
 puts("native_close_failure: pending survives restored dependency; no retry");
 /* Temporary identity mismatch, then restore exact original identity. */
 prepare();rbg_close_or_defer(1);w32(0x8015130cu,0xdead);rbg_main_service();
 assert(rbg_banks[1].failed);
 w32(0x8015130cu,0x1200);progress();
 assert(f.closes==0 && rbg_pending()==2 && rbg_banks[1].failed);
 puts("identity_failure: pending survives restored identity; no retry");
 return 0;
}
