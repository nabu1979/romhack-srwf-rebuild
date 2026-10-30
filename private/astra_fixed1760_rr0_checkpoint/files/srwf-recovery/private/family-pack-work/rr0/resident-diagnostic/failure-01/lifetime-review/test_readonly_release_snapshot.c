/* Hypothesis test only: frozen source is included unchanged. No native write
 * authority is widened. Candidate matcher is used for read-only comparison. */
#define main parent_adapter_test_main
#include "../../host-tests/test_adapter.c"
#undef main
#include "../../src/rr0_native_adapter.c"
static int candidate_readonly(struct fixture*f,unsigned v){
 struct srt_token t=f->rr.slots[v].released;const uint8_t*r=f->records+54*v;
 t.record[2]=r[2];t.record[3]=r[3];t.record[6]=r[6];t.record[7]=r[7];
 return srt_owned_locked(&f->epochs,&f->shadow,f->native.masks,&t);
}
int main(void){unsigned v,mode,n=0;struct fixture f;
 for(v=0;v<24;v++){
  setup(&f);add(&f,v,101);wr16(f.records+54*v+6,0x7fff);
  assert(!rra_force_off(&f.rr,7,101));flush(&f,1,0);
  assert(f.rr.slots[v].koff_consumed);
  f.envx[v]=0x1234;wr16(f.records+54*v+6,0x1234);f.stamp.count+=8000;
  {uint8_t before[1296];memcpy(before,f.records,sizeof before);
   assert(!released_same_bank(&f.rr,v));assert(candidate_readonly(&f,v));
   assert(!memcmp(before,f.records,sizeof before));
   assert(rra_service(&f.rr)==-1&&f.rr.failed&&f.rr.errors==1&&f.rr.slots[v].force_pending);
  }
  /* The original strict token still must not grant writes after record drift. */
  assert(!srt_owned_locked(&f.epochs,&f.shadow,f.native.masks,&f.rr.slots[v].released));
  n++;
  for(mode=0;mode<6;mode++){
   setup(&f);add(&f,v,101);wr16(f.records+54*v+6,0x7fff);assert(!rra_force_off(&f.rr,7,101));
   wr16(f.records+54*v+6,0x1234);
   if(mode==0)assert(!svl_observe(&f.epochs,v,SVL_ASSIGN));
   if(mode==1)wr16(f.records+54*v+16,2);
   if(mode==2)f.records[54*v+29]=1;
   if(mode==3)wr16(f.records+54*v+30,1);
   if(mode==4)wr32(f.kon,1u<<v);
   if(mode==5)assert(!svs_generation(&f.shadow,2));
   assert(!candidate_readonly(&f,v));n++;
  }
 }
 printf("PASS_FROZEN_READONLY_CERTIFICATE_REJECTION_REPRO_AND_NARROW_MATCHER_%u\n",n);return 0;
}
