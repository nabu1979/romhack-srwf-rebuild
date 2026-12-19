#include "rr0_run_domain.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct fake {unsigned reads,count_reads,mutate,bad;uint16_t count;};
static uint32_t r32(void*p,uint32_t a){struct fake*f=p;++f->reads;
 if(a==0x80145158u)return f->bad==1?0:0x1f801100u;
 if(a==0x8012cfdcu)return f->bad==2?0:0x1f801c00u;
 assert(a==0x8012d0a8u);return f->bad==3?1:0;
}
static uint16_t r16(void*p,uint32_t a){struct fake*f=p;++f->reads;
 if(a==0x1f801daau)return f->bad==4?0x40:0;
 assert(a==0x1f801120u);++f->count_reads;if(f->mutate)f->bad=f->mutate;return f->count;
}
static struct rqd_launch launch(void){struct rqd_launch l={RQD_ORIGINAL_SHA256,RQD_BIOS_SHA256,RQD_CORE_REVISION,1,RQD_REQUIRED_FLAGS,100,8};return l;}
int main(void){unsigned cases=0,i;struct rqd_launch l=launch();struct fake f={0};struct rqd_io io={&f,r16,r32};
 {struct rqd_domain q={0};struct rrn_stamp s=rqd_stamp(&q,io);assert(!s.qualified&&!f.reads);++cases;}
 for(i=0;i<12;++i){struct rqd_domain q={0};l=launch();
  switch(i){case 0:l.original_sha256="bad";break;case 1:l.bios_sha256="bad";break;case 2:l.core_revision="bad";break;
   case 3:l.cpu_percent=99;break;case 4:l.cpu_percent=101;break;case 5:l.ram_mib=2;break;case 6:l.run_id=0;break;
   default:l.flags^=1u<<(i-7);break;}
  assert(rqd_begin(&q,&l)==-1);l=launch();assert(rqd_begin(&q,&l)==-1);assert(!rqd_stamp(&q,io).qualified);++cases;
 }
 for(i=0;i<65536;++i){struct rqd_domain q={0};struct rrn_stamp s;l=launch();l.run_id=12345;f=(struct fake){0};f.count=(uint16_t)i;
  assert(!rqd_begin(&q,&l));s=rqd_stamp(&q,io);assert(s.qualified&&s.source==3&&s.domain==12345&&s.count==i);
  assert(f.reads==9&&f.count_reads==1);assert(rqd_begin(&q,&l)==-1);assert(!q.active);++cases;
 }
 for(i=1;i<=4;++i){unsigned late;for(late=0;late<2;++late){struct rqd_domain q={0};l=launch();f=(struct fake){0};
  assert(!rqd_begin(&q,&l));if(late)f.mutate=i;else f.bad=i;
  assert(!rqd_stamp(&q,io).qualified);assert(q.reason==RQD_GUEST_MISMATCH&&!q.active);f=(struct fake){0};
  assert(!rqd_stamp(&q,io).qualified&&!f.reads);assert(rqd_begin(&q,&l)==-1);++cases;
 }}
 for(i=RQD_INIT;i<=RQD_SHUTDOWN;++i){struct rqd_domain q={0};l=launch();f=(struct fake){0};assert(!rqd_begin(&q,&l));
  rqd_invalidate(&q,(enum rqd_reason)i);assert(!rqd_stamp(&q,io).qualified&&!f.reads&&q.reason==i);
  assert(rqd_begin(&q,&l)==-1);++cases;
 }
 {struct rqd_domain q={0};l=launch();assert(!rqd_begin(&q,&l));io.read16=0;assert(!rqd_stamp(&q,io).qualified);++cases;}
 printf("PASS %u run-domain cases; read-only IO whitelist; all low16 counts; permanent invalidation\n",cases);return 0;
}
