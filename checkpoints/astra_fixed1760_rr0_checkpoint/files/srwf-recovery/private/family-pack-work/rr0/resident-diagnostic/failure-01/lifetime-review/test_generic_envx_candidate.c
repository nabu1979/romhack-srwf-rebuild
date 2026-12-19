/* Candidate-only generic non-RR0 musical-off path with changing ENVX snapshots.
 * Original strict srt write authority is linked unchanged. */
#define main parent_adapter_test_main
#include "../host-tests/test_adapter.c"
#undef main
int main(void){unsigned v,early,i,total=0;const uint16_t levels[]={0x7000,0x4567,0x1234,1};
 for(v=0;v<24;v++)for(early=0;early<2;early++){
  struct fixture f;int cookie;setup(&f);cookie=enter(&f);claim(&f,v,101);assert(!rra_commit_owned_locked(&f.rr,101));if(cookie)exit_(&f);
  assert(!f.rr.slots[v].tracked);wr16(f.records+54*v+6,0x7fff);f.envx[v]=0x7fff;
  rra_gate(&f.rr,7,101);assert(f.rr.slots[v].force_pending&&!f.rr.unknown_force);
  if(early){wr16(f.records+54*v+6,0x7000);f.envx[v]=0x7000;}
  flush(&f,1,0);assert(f.rr.slots[v].koff_consumed);
  for(i=0;i<4;i++){
   uint8_t before[1296];f.stamp.count+=6145;f.envx[v]=levels[i];wr16(f.records+54*v+6,levels[i]);memcpy(before,f.records,sizeof before);
   assert(!rra_service(&f.rr));assert(!f.rr.failed&&!f.rr.errors&&f.rr.slots[v].force_pending&&!rra_bank_ready(&f.rr));
   assert(!memcmp(before,f.records,sizeof before));assert(!srt_owned_locked(&f.epochs,&f.shadow,f.native.masks,&f.rr.slots[v].released));
  }
  f.envx[v]=0;wr16(f.records+54*v+6,0);assert(!rra_service(&f.rr));
  assert(!f.rr.failed&&!f.rr.errors&&!f.rr.slots[v].force_pending&&rra_bank_ready(&f.rr));total++;
 }
 printf("PASS_INDEPENDENT_GENERIC_NON_RR0_ENVX_WAIT_%u\n",total);return 0;
}
