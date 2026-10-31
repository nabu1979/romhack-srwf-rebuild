#include "fast_stop.h"
static struct srt_token receipts[24];
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
unsigned srf_retire_silent_locked(const struct svl_context*e,struct svs_adapter*a,
 struct sov_masks m,unsigned bank,unsigned v){
 uint8_t*r,*s;unsigned half,bit;
 if(!e||e->poisoned||!a||!a->records||!a->shadow||!a->dirty||!m.kon||!m.kof||bank>=16||v>=24)return 0;
 r=a->records+54*v;s=a->shadow+16*v;half=v<16?0:2;bit=1u<<(v&15);
 if(!e->slots[v].epoch||e->slots[v].leased||a->leases[v].valid||rd(r+24)!=bank||r[29]||rd(r)||rd(r+4)||rd(r+30)||rd(r+42)||
    ((rd(m.kon+half)|rd(m.kof+half))&bit)||rd(s)||rd(s+2)||!(rd(s+10)&63u))return 0;
 wr(s+10,(uint16_t)(rd(s+10)&~63u));a->dirty[v]|=0x30u;return 1;
}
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
void srf_fade_capture(struct snv_binding*n,unsigned l,unsigned r,struct srf_fade*f){
 unsigned v;f->mask=0;
 if(!n||!n->epochs||!n->shadow||l>127||r>127)return;
 f->session=n->session;f->master_left=l;f->master_right=r;
 for(v=0;v<24;v++)if(tail_owned(n,v)){
  const uint8_t*s=n->shadow->shadow+16*v;
  f->left[v]=rd(s);f->right[v]=rd(s+2);
  if(f->left[v]>0x3fff||f->right[v]>0x3fff)continue;
  f->epoch[v]=n->epochs->slots[v].epoch;f->mask|=1u<<v;
 }
}
static uint16_t scale(unsigned value,unsigned now,unsigned before){
 unsigned x=before?value*now/before:0;return (uint16_t)(x>0x3fff?0x3fff:x);
}
void srf_fade_apply(struct snv_binding*n,unsigned l,unsigned r,const struct srf_fade*f){
 unsigned v;if(!n||!n->epochs||!n->shadow||f->session!=n->session||l>127||r>127)return;
 for(v=0;v<24;v++)if((f->mask&(1u<<v))&&f->epoch[v]==n->epochs->slots[v].epoch&&tail_owned(n,v)){
  uint8_t*s=n->shadow->shadow+16*v;
  wr(s,scale(f->left[v],l,f->master_left));wr(s+2,scale(f->right[v],r,f->master_right));
  n->shadow->dirty[v]|=1u;
 }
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
