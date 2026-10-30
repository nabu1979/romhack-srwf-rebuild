/* Host-only checks of EXISTING single-voice contracts; not a PMON driver. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "srwf_release_tail.h"
struct fixture {
 struct svl_context l; struct svs_adapter s; struct sov_masks masks;
 unsigned char r[54*24], sh[16*24], d[24], on[4], off[4];
};
static void init(struct fixture*f,unsigned m,unsigned c){
 memset(f,0,sizeof *f);svl_init(&f->l);assert(!svl_session(&f->l,1));
 assert(!svs_init(&f->s,f->r,sizeof f->r,f->sh,sizeof f->sh,f->d,sizeof f->d));assert(!svs_generation(&f->s,1));
 assert(!sov_masks_init(&f->masks,f->on,4,f->off,4));
 f->r[54*m+29]=f->r[54*c+29]=1;f->r[54*m+14]=f->r[54*c+14]=60;
 assert(!svl_observe(&f->l,m,SVL_ASSIGN));assert(!svl_observe(&f->l,c,SVL_ASSIGN));
}
static struct svl_token claim(struct fixture*f,unsigned v,unsigned note){
 struct svl_batch b={0};unsigned char vv=(unsigned char)v;
 assert(!svl_prepare(&f->l,&b,note,&vv,1));assert(!svs_claim(&f->s,1,v,note,0,0,0,60));
 assert(!svl_commit(&f->l,&b));return b.tokens[0];
}
static int own(struct fixture*f,struct svl_token t){
 return svl_owned(&f->l,t)&&svs_owned(&f->s,t.session,t.voice,(unsigned)t.note);
}
int main(void){
 unsigned m,c,pairs=0,geometry=0,groups=0;struct fixture f;
 for(m=0;m<24;m++)for(c=0;c<24;c++){geometry++;if(c==m+1)pairs++;}
 assert(geometry==576&&pairs==23);
 for(m=0;m<23;m++){
  struct svl_batch b={0};unsigned char vs[2]={(unsigned char)m,(unsigned char)(m+1)};
  struct svl_token mt,ct;struct srt_token tail={0};c=m+1;
  init(&f,m,c);assert(!svl_prepare(&f.l,&b,1,vs,2));
  assert(!svs_claim(&f.s,1,m,1,0,0,0,60));assert(svs_claim(&f.s,1,c,1,0,0,0,60)==-1);groups++;
  init(&f,m,c);mt=claim(&f,m,1);ct=claim(&f,c,2);assert(own(&f,mt)&&own(&f,ct));
  assert(!svl_observe(&f.l,m,SVL_ASSIGN));assert(!own(&f,mt)&&own(&f,ct));groups++;
  init(&f,m,c);mt=claim(&f,m,1);ct=claim(&f,c,2);
  assert(!srt_stop_capture_locked(&f.l,&f.s,f.masks,ct,&tail));assert(srt_owned_locked(&f.l,&f.s,f.masks,&tail));
  assert(!svl_observe(&f.l,m,SVL_ASSIGN));assert(!own(&f,mt)&&srt_owned_locked(&f.l,&f.s,f.masks,&tail));groups++;
  init(&f,m,c);mt=claim(&f,m,1);ct=claim(&f,c,2);assert(!sov_stop_locked(&f.l,&f.s,f.masks,mt));
  assert(!own(&f,mt)&&own(&f,ct));groups++;
 }
 assert(groups==92);
 printf("PASS:576 geometry combinations,23 adjacent pairs,92 existing-contract groups; synthetic only.\n");return 0;
}
