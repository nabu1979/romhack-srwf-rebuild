#include "owned_commit.h"
static uint16_t rd(const uint8_t*p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t*p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static int commit(struct svs_adapter*s,struct sov_masks m,unsigned v,int tail,struct oc_sink io){
 uint8_t*r=s->records+54*v,*sh=s->shadow+16*v,d=s->dirty[v];
 unsigned half=v<16?0:2;uint16_t bit=(uint16_t)(1u<<(v&15));
 uint16_t on=rd(m.kon+half),off=rd(m.kof+half);uint32_t base=0x1f801c00u+16*v;
 if(!io.write16||rd(r+30)||rd(r+42)||(d&~0x3du)||(tail&&((d&~5u)||(on&bit))))return -1;
 /* Same field order/paired ADSR gate as original Flush. */
 if(d&4)io.write16(io.context,base+4,rd(sh+4));
 if(d&1){io.write16(io.context,base,rd(sh));io.write16(io.context,base+2,rd(sh+2));}
 if(d&8)io.write16(io.context,base+6,rd(sh+6));
 if(d&16){io.write16(io.context,base+8,rd(sh+8));io.write16(io.context,base+10,rd(sh+10));}
 /* Write only our trigger bit. Never re-emit foreign pending bits. */
 if(off&bit)io.write16(io.context,0x1f801d8cu+half,bit);
 if(on&bit)io.write16(io.context,0x1f801d88u+half,bit);
 s->dirty[v]=0;wr(m.kon+half,(uint16_t)(on&~bit));wr(m.kof+half,(uint16_t)(off&~bit));return 0;
}
int oc_live_locked(struct svl_context*l,struct svs_adapter*s,struct sov_masks m,
 struct svl_token t,uint32_t de,uint32_t ce,uint32_t dn,uint32_t cn,struct oc_sink io){
 uint32_t bit;
 if(!l||!s||!m.kon||!m.kof||m.kon==m.kof||t.voice>=24||t.note>UINT32_MAX||!svl_owned(l,t)||!svs_owned(s,t.session,t.voice,(uint32_t)t.note))return -1;
 bit=1u<<t.voice;
 if(((de^ce)|(dn^cn))&bit)return -1; /* mode ownership not proven: no write */
 return commit(s,m,t.voice,0,io);
}
int oc_tail_locked(struct svl_context*l,struct svs_adapter*s,struct sov_masks m,
 const struct srt_token*t,struct oc_sink io){
 if(!srt_owned_locked(l,s,m,t))return -1;
 return commit(s,m,t->voice,1,io);
}
