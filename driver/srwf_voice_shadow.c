#include "srwf_voice_shadow.h"
static uint16_t rd(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static void wr(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static int match(const struct svs_adapter *a,unsigned v,const struct svs_lease *l){
 const uint8_t *r=a->records+54*v;
 return r[29]==1&&rd(r+16)==l->owner&&rd(r+24)==l->vab&&rd(r+20)==l->program&&rd(r+14)==l->key;
}
int svs_init(struct svs_adapter *a,uint8_t *r,uint32_t nr,uint8_t *s,uint32_t ns,uint8_t *d,uint32_t nd){
 unsigned i;if(!a||!r||!s||!d||nr<54*24||ns<16*24||nd<24)return -1;
 a->records=r;a->shadow=s;a->dirty=d;a->generation=0;for(i=0;i<24;i++)a->leases[i].valid=0;return 0;
}
int svs_generation(struct svs_adapter *a,uint32_t g){
 unsigned i;if(!a||!g||g<=a->generation)return -1;a->generation=g;for(i=0;i<24;i++)a->leases[i].valid=0;return 0;
}
int svs_claim(struct svs_adapter *a,uint32_t g,unsigned v,uint32_t note,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key){
 struct svs_lease l;unsigned i;
 if(!a||g!=a->generation||!g||v>=24||!note||owner>=5||vab>=16||program>=128||key>127)return -1;
 l.note=note;l.owner=owner;l.vab=vab;l.program=program;l.key=key;l.valid=1;
 if(!match(a,v,&l))return -1;
 for(i=0;i<24;i++)if(a->leases[i].valid&&a->leases[i].note==note)return -1;
 if(a->leases[v].valid&&note<=a->leases[v].note)return -1;
 a->leases[v]=l;
 /* A new owned note must initialize both envelope registers, even if equal. */
 a->dirty[v]|=0x30;return 0;
}
int svs_owned(const struct svs_adapter *a,uint32_t g,unsigned v,uint32_t note){
 return a&&g&&g==a->generation&&v<24&&a->leases[v].valid&&a->leases[v].note==note&&match(a,v,&a->leases[v]);
}
int svs_apply(struct svs_adapter *a,uint32_t g,unsigned v,uint32_t note,struct svs_values x){
 uint8_t *r,*s,changed;
 if(!svs_owned(a,g,v,note)||x.left>0x3fff||x.right>0x3fff||!x.pitch||x.pitch>0x3fff)return -1;
 r=a->records+54*v;s=a->shadow+16*v;
 /* Original Flush executes auto callbacks before consuming shadow. */
 if(rd(r+30)||rd(r+42))return -1;
 /* Original Flush gates the paired ADSR write on bit0x10. */
 changed=(uint8_t)((rd(s+8)!=x.adsr1||rd(s+10)!=x.adsr2)?0x30:0);
 wr(s,x.left);wr(s+2,x.right);wr(s+4,x.pitch);wr(s+8,x.adsr1);wr(s+10,x.adsr2);wr(r+4,x.pitch);
 /* Identical ADSR MMIO writes reset the SPU envelope counter. */
 a->dirty[v]|=(uint8_t)(0x05|changed); /* preserve sample/start and all other pending dirty bits */
 return 0;
}
