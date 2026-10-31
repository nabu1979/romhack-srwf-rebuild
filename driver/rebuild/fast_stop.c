#include "fast_stop.h"
static struct srt_token receipts[24];
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
void srf_remember(const struct srt_token*t){if(t&&t->valid&&t->voice<24)receipts[t->voice]=*t;}
static int tail_owned(struct snv_binding*n,unsigned v){
 struct srt_token t=receipts[v];const uint8_t*r=n->shadow->records+54*v;unsigned i;
 if(t.voice!=v)return 0;
 /* Native Flush writes allocator age(+2) and sampled ENVX(+6). Neither is an
  * allocation identity. All other record bytes, epoch, session and pointers
  * remain strict; pending new KON and every allocator mutation reject writes. */
 for(i=2;i<4;i++)t.record[i]=r[i];for(i=6;i<8;i++)t.record[i]=r[i];
 return srt_owned_locked(n->epochs,n->shadow,n->masks,&t);
}
unsigned srf_fast_stop(struct sln_adapter*a){
 struct snv_binding*n;unsigned v,changed=0;int cookie;
 if(!a||!a->bound||!(n=a->native)||!n->epochs||!n->shadow)return 0;
 cookie=n->api.enter(n->api.opaque);
 for(v=0;v<24;v++){
  uint8_t*r=n->shadow->records+54*v,*s=n->shadow->shadow+16*v;
  int live=n->valid[v]&&svl_owned(n->epochs,n->notes[v])&&svs_owned(n->shadow,n->session,v,(uint32_t)n->notes[v].note);
  if(rd(r+30)||rd(r+42)||(!live&&!tail_owned(n,v)))continue;
  if(rd(s+10)&63u){wr(s+10,(uint16_t)(rd(s+10)&~63u));n->shadow->dirty[v]|=0x30u;++changed;}
 }
 if(cookie==1)n->api.exit(n->api.opaque);return changed;
}
