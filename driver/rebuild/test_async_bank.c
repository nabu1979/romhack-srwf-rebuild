/* Synthetic MMIO; verifies asynchronous ownership proof, not SPU timing. */
#define main original_fixture_main
#include "bank_fixture.c"
#undef main
static int close_custom(int b){
#ifdef SRB_SCOPED
 rbg_mark_custom((unsigned)b);
#endif
 return rbg_close_or_defer(b);
}
static void flush_idle(void){produce(0,0);}
#ifdef SRB_RETIRE
static unsigned releases;
void srwf_retiring_release(unsigned b,unsigned v){assert(!f.irq&&b==1&&v==3);++releases;}
#endif
int main(void){unsigned before;
 prepare();assert(!off_serial[3]);assert(rbg_flush_state.submitted_off==8);
 before=f.reads;flush_idle();assert(f.reads-before<100);assert(off_serial[3]==2);
 close_custom(1);aged();rbg_main_service();assert(f.closes==1&&!rbg_pending());
 /* Pending hardware: one observation, no false completion and no 4096 loop. */
 prepare();f.drain_after=UINT32_MAX;hw(0x1f801d8cu,8);before=f.reads;
 flush_idle();assert(f.reads-before<100&&!off_serial[3]);close_custom(1);aged();rbg_main_service();assert(!f.closes);
 hw(0x1f801d8cu,0);flush_idle();rbg_main_service();aged();rbg_main_service();assert(f.closes==1);
 /* A stolen/reassigned voice cannot receive the old epoch's OFF credit. */
 prepare();f.ep.slots[3].epoch=2;flush_idle();assert(off_epoch[3]==1);
 close_custom(1);aged();rbg_main_service();assert(!f.closes);
 /* New ON after the OFF invalidates the old quiet sequence. */
 prepare();flush_idle();produce(8,0);close_custom(1);aged();rbg_main_service();assert(!f.closes);
 /* Simultaneous ON/OFF remains ambiguous and never frees a bank. */
 reset();loaded(1);voice(1,3);produce(8,8);flush_idle();close_custom(1);aged();rbg_main_service();assert(!f.closes);
 assert(rbg_status()->polls==0);
#ifdef SRB_SCOPED
 reset();custom_banks=0;loaded(1);voice(1,3);hw(0x1f801c0cu+16*3,32767);
 before=f.reads;flush_idle();assert(f.reads==before);
 assert(!rbg_close_or_defer(1)&&!rbg_pending()&&!f.closes);
 {int cookie=lock(0);close_native(0,1);if(cookie)unlock(0);}rbg_native_closed(1);
 assert(!rbg_poisoned(1)&&rbg_diagnostics.generation[1]==2);
 loaded(1);rbg_mark_custom(1);assert(rbg_close_or_defer(1));
 rbg_native_closed(1);assert(rbg_pending()&&custom_banks==2); /* no pretend close */
#endif
#ifdef SRB_RETIRE
 prepare();flush_idle();hw(0x1f801c0cu+16*3,32647);close_custom(1);
 releases=0;aged();rbg_main_service();assert(releases&&!f.closes&&rbg_pending());
 /* A shadow write cannot substitute for actual SPU silence. */
 hw(0x1f801c0cu+16*3,0);rbg_main_service();assert(f.closes==1&&!rbg_pending());
 prepare();flush_idle();hw(0x1f801c0cu+16*3,32647);w16(0x80150fc0u+16*3,1);
 releases=0;close_custom(1);aged();rbg_main_service();assert(!releases&&!f.closes);
 prepare();flush_idle();hw(0x1f801c0cu+16*3,32647);w16(RECORDS+54*3+24,2);
 releases=0;close_custom(1);aged();rbg_main_service();assert(!releases&&!f.closes);
#endif
 puts("PASS: deferred OFF proof, pending hardware, captured epoch, rekey, ambiguous batch; zero busy polling");return 0;
}
