#define main old_fixture_main
#include "rr0_fixture.c"
#undef main
#include "fast_stop.h"
int main(void){struct fixture f;unsigned v;
 for(v=0;v<24;v++){
  setup(&f);add(&f,v,101);flush(&f,1,1u<<v);
  assert(!f.rr.consumed&&!f.rr.polls&&f.rr.submitted_on==(1u<<v));
  flush(&f,1,0);assert(f.rr.consumed==1&&!f.rr.submitted_on&&!f.rr.failed);
  rra_gate(&f.rr,7,101);f.endx=1u<<v;f.stamp.count+=6145;
  assert(!rra_service(&f.rr));assert_released(&f,v);
  setup(&f);f.consume_at=0;add(&f,v,101);flush(&f,1,1u<<v);
  rra_flush_enter(&f.rr);assert(!f.rr.consumed&&!f.rr.failed&&f.syncs==2);rra_capture_emit(&f.rr,0,0);rra_capture_emit(&f.rr,1,0);rra_flush_leave(&f.rr);
  assert(!f.rr.polls);f.consume_at=1;flush(&f,1,0);assert(f.rr.consumed==1);
  setup(&f);add(&f,v,101);flush(&f,1,1u<<v);
  assert(!svl_observe(&f.epochs,v,SVL_ASSIGN));flush(&f,1,0);assert(!f.rr.consumed&&!f.rr.submitted_on);
  setup(&f);add(&f,v,101);flush(&f,1,1u<<v);flush(&f,1,0);
  assert(!rra_force_off(&f.rr,7,101));flush(&f,1,0);assert(!f.rr.slots[v].koff_consumed);
  flush(&f,1,0);assert(f.rr.slots[v].koff_consumed);f.stamp.count+=6145;
  f.envx[v]=1;assert(!rra_service(&f.rr));assert(f.rr.slots[v].force_pending);
  f.envx[v]=0;assert(!rra_service(&f.rr));assert(!f.rr.slots[v].force_pending&&!f.rr.polls);
 }
 setup(&f);add(&f,1,101);wr16(f.shadows+16+10,0xd02e);
 assert(srf_fast_stop(&f.layer)==1);assert(rd32(f.shadows+16+8)>>16==0xd000);
 assert(!rra_force_off(&f.rr,7,101));srf_remember(&f.layer.tails[1].token);
 wr16(f.shadows+16+10,0xd02e);wr16(f.records+54+2,99);wr16(f.records+54+6,1783);
 f.layer.tails[1].token.valid=0;assert(srf_fast_stop(&f.layer)==1);
 wr16(f.shadows+16+10,0xd02e);assert(!svl_observe(&f.epochs,1,SVL_ASSIGN));
 assert(!srf_fast_stop(&f.layer));assert((rd32(f.shadows+16+8)>>16)==0xd02e);
 /* Native-only, stopped, silent residual: no custom receipt is required.
  * Live leases, another bank and nonzero volume are never touched. */
 setup(&f);add(&f,1,101);assert(!rra_force_off(&f.rr,7,101));
 {unsigned b=f.records[54+24];
 f.epochs.slots[1].active=1; /* Native assignment marker can outlive native Stop. */
 wr16(f.records+54+6,32647);
 wr16(f.shadows+16,0);wr16(f.shadows+18,0);wr16(f.shadows+26,0x5fde);
 memset(f.kon,0,sizeof f.kon);memset(f.kof,0,sizeof f.kof);
 assert(srf_retire_silent_locked(&f.epochs,&f.shadow,f.native.masks,b,1)==1);
 assert((rd32(f.shadows+24)>>16)==0x5fc0);
 assert((rd32(f.records+54+4)>>16)==32647); /* Never pretend ENVX is zero. */
 wr16(f.shadows+26,0x5fde);wr16(f.shadows+16,1);
 assert(!srf_retire_silent_locked(&f.epochs,&f.shadow,f.native.masks,b,1));
 wr16(f.shadows+16,0);assert(!srf_retire_silent_locked(&f.epochs,&f.shadow,f.native.masks,(b+1)%16,1));
 f.epochs.slots[1].leased=1;assert(!srf_retire_silent_locked(&f.epochs,&f.shadow,f.native.masks,b,1));
 }
 setup(&f);add(&f,1,101);assert(!rra_force_off(&f.rr,7,101));srf_remember(&f.layer.tails[1].token);
 {struct srf_fade fade;unsigned i;
 wr16(f.records+54+2,99);wr16(f.records+54+6,32647);
 wr16(f.shadows+16,1000);wr16(f.shadows+18,2000);
 srf_fade_capture(&f.native,100,100,&fade);assert(fade.mask==2);
 /* Native ramp recalculates the obsolete native gain; restore custom fade. */
 wr16(f.shadows+16,12000);wr16(f.shadows+18,14000);
 srf_fade_apply(&f.native,50,25,&fade);assert(rd32(f.shadows+16)==(500u|(500u<<16)));
 srf_fade_capture(&f.native,50,25,&fade);srf_fade_apply(&f.native,0,0,&fade);assert(!rd32(f.shadows+16));
 wr16(f.shadows+16,321);srf_fade_capture(&f.native,127,127,&fade);
 for(i=0;i<54;i++)if(i!=2&&i!=3&&i!=6&&i!=7){
  struct srf_fade rejected;f.records[54+i]^=1;
  srf_fade_capture(&f.native,127,127,&rejected);assert(!rejected.mask);f.records[54+i]^=1;
 }
 assert(!svl_observe(&f.epochs,1,SVL_ASSIGN));srf_fade_apply(&f.native,0,0,&fade);assert((rd32(f.shadows+16)&65535u)==321);
 }
 puts("PASS asynchronous record9, silent retirement and released-voice fade guards; zero polls");return 0;
}
