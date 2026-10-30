#include "rr0_run_domain.h"
static int equal(const char *a,const char *b){
 unsigned i;if(!a||!b)return 0;
 for(i=0;a[i]&&b[i];++i)if(a[i]!=b[i])return 0;
 return a[i]==b[i];
}
int rqd_begin(struct rqd_domain*q,const struct rqd_launch*l){
 if(!q)return -1;
 if(q->attempted){rqd_invalidate(q,RQD_INIT);return -1;}
 q->attempted=1;q->active=0;q->reason=RQD_INIT;
 if(!l||!l->run_id||l->flags!=RQD_REQUIRED_FLAGS||l->cpu_percent!=100||l->ram_mib!=8||
    !equal(l->original_sha256,RQD_ORIGINAL_SHA256)||!equal(l->bios_sha256,RQD_BIOS_SHA256)||
    !equal(l->core_revision,RQD_CORE_REVISION))return -1;
 q->run_id=l->run_id;q->reason=0;q->active=1;return 0;
}
void rqd_invalidate(struct rqd_domain*q,enum rqd_reason why){
 if(!q)return;
 q->active=0;q->attempted=1;if(!q->reason)q->reason=why?((uint32_t)why):RQD_GUEST_MISMATCH;
}
static int guest_ok(struct rqd_io io){
 return io.read32(io.context,0x80145158u)==0x1f801100u&&
        io.read32(io.context,0x8012cfdcu)==0x1f801c00u&&
        !(io.read32(io.context,0x8012d0a8u)&1u)&&
        !(io.read16(io.context,0x1f801daau)&0x40u);
}
struct rrn_stamp rqd_stamp(struct rqd_domain*q,struct rqd_io io){
 struct rrn_stamp s={0,0,0,RRN_TIMER2_CPU_MAX};
 if(!q||!q->active)return s;
 s.domain=q->run_id;
 if(!io.read16||!io.read32||!guest_ok(io)){
  rqd_invalidate(q,RQD_GUEST_MISMATCH);return s;
 }
 s.count=io.read16(io.context,0x1f801120u);
 if(!guest_ok(io)){rqd_invalidate(q,RQD_GUEST_MISMATCH);return s;}
 s.qualified=1;return s;
}
