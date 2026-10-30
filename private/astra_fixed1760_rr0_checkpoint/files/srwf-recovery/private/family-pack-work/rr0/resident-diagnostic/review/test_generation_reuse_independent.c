/* Independent bounded same-ID/address/header generation reuse oracle.
 * Reuses the parent's explicit synthetic MMIO fixture, not real SPU timing. */
#define main parent_test_main
#include "../generation-guard/test_bank_generations.c"
#undef main
int main(void){
 unsigned i;
 reset();loaded(1);loaded(2);voice(2,4);
 for(i=0;i<3;i++){
  if(i)loaded(1);
  f.ep.slots[3].epoch=(uint64_t)i+1u;
  w16(RECORDS+54*3+16,5);w16(RECORDS+54*3+24,1);
  rbg_observe_foreign(1,3);
  produce(1u<<3,0);produce(0,1u<<3);
  assert(rbg_close_or_defer(1)==1);f.now=(uint16_t)(f.now+8000);rbg_tail_service();assert(f.closes==i);rbg_main_service();
  assert(f.closes==i+1u&&!rbg_pending()&&!rbg_poisoned(1));
  assert(rbg_diagnostics.generation[1]==i+2u&&rbg_diagnostics.historical_mask[1]==0);
  assert(rbg_poisoned(2)&&rbg_diagnostics.generation[2]==1&&rbg_diagnostics.historical_mask[2]==(1u<<4));
 }
 puts("PASS_INDEPENDENT_THREE_SAME_ID_ADDRESS_HEADER_GENERATIONS_OTHER_BANK_RETAINED");return 0;
}
