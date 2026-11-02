/* Differential lifecycle contract: synthetic receipts, no private audio. */
#include "layer_player.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int unbind_failure,stop_failure,close_failure,release_failure;
static unsigned calls;
static int unbind(void *ctx,uint32_t g){(void)ctx;(void)g;calls=calls*10+1;return unbind_failure;}
static int close_bank(void *ctx,const struct sr_song *s,uint32_t g){(void)ctx;(void)s;(void)g;calls=calls*10+3;return close_failure;}
static int legacy_start(void *ctx,const struct sr_song*s,uint32_t g){(void)ctx;(void)s;(void)g;assert(0);return -1;}
static int legacy_step(void *ctx,uint32_t g,unsigned b,int p){(void)ctx;(void)g;(void)b;(void)p;assert(0);return -1;}
static int legacy_stop(void *ctx,uint32_t g){(void)ctx;(void)g;assert(0);return -1;}
void slc_init(struct slc_player *p){memset(p,0,sizeof *p);}
void sln_init(struct sln_adapter *p){memset(p,0,sizeof *p);}
int lsp_stop(struct lsp_policy*p,struct slc_player*c,uint32_t g){(void)p;(void)c;(void)g;calls=calls*10+2;return stop_failure;}
int sr_release(struct sr_selection*s,uint32_t g,int retired){
 calls=calls*10+4;assert(g==s->generation&&retired);
 if(release_failure)return -1;
 s->pinned=0;s->bank=0;s->song=0;return 0;
}
int main(void){
 struct lp_player p;struct snv_binding n;struct sr_song s={.kind=SR_LAYER_V2};
 struct lp_ops ops={0,legacy_start,legacy_step,legacy_stop,unbind,close_bank};
 unsigned test;
 assert(lp_init(0,ops)==LP_INVALID);
 for(test=0;test<17;test++){
  int rc;
  memset(&n,0,sizeof n);assert(lp_init(&p,ops)==0);
  p.selected.song=&s;p.selected.generation=7;p.selected.pinned=1;p.active=1;p.native=&n;
  calls=0;unbind_failure=stop_failure=close_failure=release_failure=0;
  switch(test){
  case 1:unbind_failure=1;break;
  case 2:stop_failure=1;break;
  case 3:p.layer.bound=1;break;
  case 4:p.layer.unresolved=1;break;
  case 5:n.fault=1;break;
  case 6:p.layer.notes[23].live=1;break;
  case 7:p.layer.tails[23].token.valid=1;break;
  case 8:n.valid[23]=1;break;
  case 9:close_failure=1;break;
  case 10:release_failure=1;break;
  case 11:p.unbound=1;p.active=0;break;
  case 12:p.stopped=1;break;
  case 13:p.selected.generation=8;break;
  case 14:p.selected.pinned=0;break;
  case 15:assert(lp_pause(&p,7,1)==0&&p.paused);assert(lp_pause(&p,7,0)==0&&!p.paused);break;
  case 16:p.fault=1;assert(lp_pause(&p,7,1)==LP_BUSY);break;
  }
  rc=lp_stop(&p,7);
  if(test==0||test==11||test==12||test==15)assert(rc==0&&!p.selected.pinned&&!p.native);
  if(test>=3&&test<=8)assert(rc==LP_FAILED&&p.selected.pinned&&p.native==&n&&calls==12);
  if(test==1)assert(rc==LP_FAILED&&p.active&&p.selected.pinned&&calls==1);
  if(test==9)assert(rc==LP_FAILED&&p.selected.pinned&&calls==123);
  if(test==10)assert(rc==LP_FAILED&&p.selected.pinned&&calls==1234);
  if(test==13||test==14)assert(rc==LP_STALE&&!calls);
  printf("%u %d %u %u %u %u %u %u\n",test,rc,calls,p.selected.pinned,p.active,p.unbound,p.stopped,p.fault);
  /* Repeated stop after failed close/receipt must retain the same ordering. */
  if(test==9){calls=0;close_failure=0;assert(lp_stop(&p,7)==LP_FAILED);assert(calls==34&&!p.selected.pinned);}
 }
#ifdef F_V2_ONLY
 ops.legacy_start=0;ops.legacy_step=0;ops.legacy_stop=0;
 assert(lp_init(&p,ops)==0);
 p.selected.song=&s;p.selected.generation=7;p.selected.pinned=1;p.native=&n;
 s.kind=SR_LEGACY_V1;calls=0;
 assert(lp_stop(&p,7)==LP_INVALID&&!calls&&p.selected.pinned);
 s.kind=SR_LAYER_V2;p.native=0;
 assert(lp_stop(&p,7)==LP_INVALID&&!calls&&p.selected.pinned);
#endif
 return 0;
}
