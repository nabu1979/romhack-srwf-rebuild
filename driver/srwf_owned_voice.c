#include "srwf_owned_voice.h"
static uint16_t rd(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
int sov_masks_init(struct sov_masks *m,uint8_t *on,uint32_t non,uint8_t *off,uint32_t noff){
 if(!m)return -1;
 m->kon=0;m->kof=0;
 if(!on||!off||non<4||noff<4)return -1;
 if((uintptr_t)on>(uintptr_t)off ? (uintptr_t)on-(uintptr_t)off<4 : (uintptr_t)off-(uintptr_t)on<4)return -1;
 m->kon=on;m->kof=off;return 0;
}
static int own(struct svl_context *l,struct svs_adapter *s,struct svl_token t){
 return t.note<=UINT32_MAX&&svl_owned(l,t)&&svs_owned(s,t.session,t.voice,(uint32_t)t.note);
}
int sov_apply_locked(struct svl_context *l,struct svs_adapter *s,struct svl_token t,struct svs_values x){
 if(!own(l,s,t))return -1;
 return svs_apply(s,t.session,t.voice,(uint32_t)t.note,x);
}
int sov_stop_locked(struct svl_context *l,struct svs_adapter *s,struct sov_masks m,struct svl_token t){
 uint8_t *r;unsigned half;uint16_t bit,on,off;
 if(!m.kon||!m.kof||m.kon==m.kof||!own(l,s,t))return -1;
 r=s->records+54*t.voice;
 if(rd(r+30)||rd(r+42))return -1; /* unreviewed original auto-update conflict */
 half=t.voice<16?0:2;bit=(uint16_t)(1u<<(t.voice&15));
 on=(uint16_t)(rd(m.kon+half)&~bit);off=(uint16_t)(rd(m.kof+half)|bit);
 if(svl_observe(l,t.voice,SVL_RELEASE))return -1;
 r[29]=0;wr(r,0);wr(r+4,0);
 wr(m.kof+half,off);wr(m.kon+half,on);s->leases[t.voice].valid=0;
 return 0;
}
