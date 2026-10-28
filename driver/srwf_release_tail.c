#include "srwf_release_tail.h"
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t*p,uint16_t x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
int srt_stop_capture_locked(struct svl_context*l,struct svs_adapter*s,
 struct sov_masks m,struct svl_token live,struct srt_token*out){
 struct srt_token t={0};unsigned i;
 if(!out||!l||!s||live.note>UINT32_MAX||!svl_owned(l,live)||
    !svs_owned(s,live.session,live.voice,(uint32_t)live.note))return -1;
 if(sov_stop_locked(l,s,m,live))return -1;
 t.context=l;t.adapter=s;t.records=s->records;t.shadow=s->shadow;t.dirty=s->dirty;t.kon=m.kon;
 t.epoch=l->slots[live.voice].epoch;t.session=live.session;t.note=(uint32_t)live.note;t.voice=live.voice;t.valid=1;
 for(i=0;i<54;i++)t.record[i]=s->records[54*live.voice+i];
 *out=t;return 0;
}
int srt_owned_locked(const struct svl_context*l,const struct svs_adapter*s,
 struct sov_masks m,const struct srt_token*t){
 const struct svl_slot *v;const uint8_t*r;unsigned i,half,bit;
 if(!l||!s||!t||!t->valid||!t->note||!t->epoch||!t->session||t->voice>=24||
    l->poisoned||t->context!=l||t->adapter!=s||l->session!=t->session||s->generation!=t->session||
    !s->records||!s->shadow||!s->dirty||!m.kon||!m.kof||
    t->records!=s->records||t->shadow!=s->shadow||t->dirty!=s->dirty||t->kon!=m.kon)return 0;
 v=&l->slots[t->voice];r=s->records+54*t->voice;
 if(v->epoch!=t->epoch||v->active||v->leased||v->note||s->leases[t->voice].valid||
    r[29]||rd(r)||rd(r+4)||rd(r+30)||rd(r+42))return 0;
 for(i=0;i<54;i++)if(r[i]!=t->record[i])return 0;
 half=t->voice<16?0:2;bit=1u<<(t->voice&15);
 return !(rd(m.kon+half)&bit);
}
int srt_apply_locked(struct svl_context*l,struct svs_adapter*s,struct sov_masks m,
 const struct srt_token*t,uint16_t left,uint16_t right,uint16_t pitch){
 uint8_t*p;
 if(left>0x3fff||right>0x3fff||!pitch||pitch>0x3fff||!srt_owned_locked(l,s,m,t))return -1;
 p=s->shadow+16*t->voice;wr(p,left);wr(p+2,right);wr(p+4,pitch);s->dirty[t->voice]|=5;return 0;
}
