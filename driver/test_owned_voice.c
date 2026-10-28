#include "srwf_owned_voice.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static uint8_t records[54*24],shadow[16*24],dirty[24],kon[4],kof[4];
static struct svl_context lc;static struct svs_adapter sc;static struct sov_masks m;
static void w(uint8_t*p,unsigned v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static unsigned r(uint8_t*p){return p[0]|(p[1]<<8);}
static struct svl_token setup(unsigned voice){
 struct svl_batch b={0};uint8_t v=(uint8_t)voice,*p;
 memset(records,0,sizeof records);memset(shadow,0x55,sizeof shadow);memset(dirty,0,sizeof dirty);
 memset(kon,0xff,4);memset(kof,0xa5,4);svl_init(&lc);assert(!svl_session(&lc,1));
 assert(!svs_init(&sc,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&sc,1));
 assert(!svl_observe(&lc,v,SVL_ASSIGN));p=records+54*v;p[29]=1;w(p,77);w(p+4,1000);w(p+6,42);w(p+14,60);w(p+16,1);w(p+20,3);w(p+24,2);
 assert(!svl_prepare(&lc,&b,4,&v,1));assert(!svl_commit(&lc,&b));assert(!svs_claim(&sc,1,v,4,1,2,3,60));
 assert(!sov_masks_init(&m,kon,4,kof,4));return b.tokens[0];
}
int main(void){
 unsigned v,j;struct svs_values x={100,200,4096,0x27ff,0xcfaa};
 for(v=0;v<24;v++){
  struct svl_token t=setup(v);uint8_t before[sizeof records],expect[sizeof records],on[4],off[4],sh[sizeof shadow];unsigned h=v<16?0:2,bit=1u<<(v&15);
  assert(!sov_apply_locked(&lc,&sc,t,x));assert(r(shadow+16*v)==100);assert(r(shadow+16*v+2)==200);
  for(j=0;j<24;j++)if(j!=v){assert(!dirty[j]);assert(shadow[16*j]==0x55);}
  memcpy(before,records,sizeof before);memcpy(expect,before,sizeof expect);memcpy(on,kon,4);memcpy(off,kof,4);memcpy(sh,shadow,sizeof sh);
  expect[54*v+29]=0;w(expect+54*v,0);w(expect+54*v+4,0);w(on+h,r(on+h)&~bit);w(off+h,r(off+h)|bit);
  assert(!sov_stop_locked(&lc,&sc,m,t));assert(!memcmp(records,expect,sizeof expect));assert(!memcmp(kon,on,4));assert(!memcmp(kof,off,4));assert(!memcmp(shadow,sh,sizeof sh));
  assert(!svl_owned(&lc,t));assert(sov_stop_locked(&lc,&sc,m,t));assert(sov_apply_locked(&lc,&sc,t,x));assert(!memcmp(records,expect,sizeof expect));
 }
 {struct svl_token t=setup(3);uint8_t a[sizeof records],b[sizeof shadow],on[4],off[4];
  assert(!svl_observe(&lc,3,SVL_ASSIGN)); /* exact same original tuple: ABA */
  memcpy(a,records,sizeof a);memcpy(b,shadow,sizeof b);memcpy(on,kon,4);memcpy(off,kof,4);
  assert(sov_apply_locked(&lc,&sc,t,x));assert(sov_stop_locked(&lc,&sc,m,t));assert(!memcmp(a,records,sizeof a));assert(!memcmp(b,shadow,sizeof b));assert(!memcmp(on,kon,4));assert(!memcmp(off,kof,4));}
 {struct svl_token t=setup(0);w(records+30,1);assert(sov_stop_locked(&lc,&sc,m,t));assert(records[29]==1);assert(svl_owned(&lc,t));}
 {uint8_t overlap[8];assert(sov_masks_init(&m,overlap,4,overlap+1,4));assert(!m.kon&&!m.kof);}
 puts("owned voice: 24 bit positions, foreign masks, stale/ABA, autoupdate guards passed");return 0;
}
