/* Synthetic MMIO; verifies asynchronous ownership proof, not SPU timing. */
#define main original_fixture_main
#include "bank_fixture.c"
#undef main
static void flush_idle(void){produce(0,0);}
int main(void){unsigned before;
 prepare();assert(!off_serial[3]);assert(rbg_flush_state.submitted_off==8);
 before=f.reads;flush_idle();assert(f.reads-before<100);assert(off_serial[3]==2);
 rbg_close_or_defer(1);aged();rbg_main_service();assert(f.closes==1&&!rbg_pending());
 /* Pending hardware: one observation, no false completion and no 4096 loop. */
 prepare();f.drain_after=UINT32_MAX;hw(0x1f801d8cu,8);before=f.reads;
 flush_idle();assert(f.reads-before<100&&!off_serial[3]);rbg_close_or_defer(1);aged();rbg_main_service();assert(!f.closes);
 hw(0x1f801d8cu,0);flush_idle();rbg_main_service();aged();rbg_main_service();assert(f.closes==1);
 /* A stolen/reassigned voice cannot receive the old epoch's OFF credit. */
 prepare();f.ep.slots[3].epoch=2;flush_idle();assert(off_epoch[3]==1);
 rbg_close_or_defer(1);aged();rbg_main_service();assert(!f.closes);
 /* New ON after the OFF invalidates the old quiet sequence. */
 prepare();flush_idle();produce(8,0);rbg_close_or_defer(1);aged();rbg_main_service();assert(!f.closes);
 /* Simultaneous ON/OFF remains ambiguous and never frees a bank. */
 reset();loaded(1);voice(1,3);produce(8,8);flush_idle();rbg_close_or_defer(1);aged();rbg_main_service();assert(!f.closes);
 assert(rbg_status()->polls==0);
 puts("PASS: deferred OFF proof, pending hardware, captured epoch, rekey, ambiguous batch; zero busy polling");return 0;
}
