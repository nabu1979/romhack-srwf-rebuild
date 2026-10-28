#include "srwf_release_tail.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static uint8_t records[54*24],shadow[16*24],dirty[24],kon[4],kof[4];
static struct svl_context lc;static struct svs_adapter sc;static struct sov_masks m;
static void w(uint8_t*p,unsigned v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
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
 unsigned v,j;struct srt_token tail;
 for(v=0;v<24;v++){
  struct svl_token live=setup(v);uint8_t rec[sizeof records],sh[sizeof shadow],on[4],off[4],dt[24];
  assert(!srt_stop_capture_locked(&lc,&sc,m,live,&tail));assert(srt_owned_locked(&lc,&sc,m,&tail));
  assert(!svl_owned(&lc,live)&&!svs_owned(&sc,1,v,4));
  memcpy(rec,records,sizeof rec);memcpy(sh,shadow,sizeof sh);memcpy(on,kon,4);memcpy(off,kof,4);memcpy(dt,dirty,24);
  assert(!srt_apply_locked(&lc,&sc,m,&tail,100,200,4096));
  w(sh+16*v,100);w(sh+16*v+2,200);w(sh+16*v+4,4096);dt[v]|=5;
  assert(!memcmp(records,rec,sizeof rec)&&!memcmp(shadow,sh,sizeof sh)&&!memcmp(dirty,dt,24));
  assert(!memcmp(kon,on,4)&&!memcmp(kof,off,4));
  assert(srt_apply_locked(&lc,&sc,m,&tail,0x4000,0,1));assert(srt_apply_locked(&lc,&sc,m,&tail,0,0,0));
  assert(!memcmp(shadow,sh,sizeof sh));
  /* Identical tuple/record after a new allocation and release: epoch rejects ABA. */
  assert(!svl_observe(&lc,v,SVL_ASSIGN));assert(!svl_observe(&lc,v,SVL_RELEASE));
  assert(!srt_owned_locked(&lc,&sc,m,&tail));assert(srt_apply_locked(&lc,&sc,m,&tail,300,400,1));
  assert(!memcmp(records,rec,sizeof rec)&&!memcmp(shadow,sh,sizeof sh));
 }
 for(j=0;j<54;j++){
  struct svl_token live=setup(2);uint8_t sh[sizeof shadow];
  assert(!srt_stop_capture_locked(&lc,&sc,m,live,&tail));records[54*2+j]^=1;
  memcpy(sh,shadow,sizeof sh);assert(!srt_owned_locked(&lc,&sc,m,&tail));
  assert(srt_apply_locked(&lc,&sc,m,&tail,1,2,3));assert(!memcmp(sh,shadow,sizeof sh));
 }
 {struct svl_token live=setup(0);uint8_t sh[sizeof shadow];
  assert(!srt_stop_capture_locked(&lc,&sc,m,live,&tail));memcpy(sh,shadow,sizeof sh);
  kon[0]|=1;assert(srt_apply_locked(&lc,&sc,m,&tail,1,2,3));kon[0]&=(uint8_t)~1;
  assert(srt_owned_locked(&lc,&sc,m,&tail));assert(!svl_session(&lc,2));
  assert(srt_apply_locked(&lc,&sc,m,&tail,1,2,3));assert(!memcmp(sh,shadow,sizeof sh));
 }
 {struct svl_token live=setup(0);struct srt_token before;
  memset(&tail,0xa5,sizeof tail);before=tail;w(records+30,1);
  assert(srt_stop_capture_locked(&lc,&sc,m,live,&tail));assert(!memcmp(&tail,&before,sizeof tail));
  assert(svl_owned(&lc,live));assert(records[29]==1);
 }
 {struct svl_token live=setup(0);struct svs_adapter other;struct svl_context other_l;
  assert(!srt_stop_capture_locked(&lc,&sc,m,live,&tail));other=sc;other_l=lc;
  assert(!srt_owned_locked(&other_l,&sc,m,&tail));assert(!srt_owned_locked(&lc,&other,m,&tail));
  lc.poisoned=1;assert(!srt_owned_locked(&lc,&sc,m,&tail));
 }
 assert(!srt_owned_locked(0,&sc,m,&tail));assert(!srt_owned_locked(&lc,0,m,&tail));
 assert(!srt_owned_locked(&lc,&sc,m,0));
 puts("release tail: isolated snapshot/epoch guard, 24 voices, 54 record mutations, ABA and foreign writes passed");return 0;
}
