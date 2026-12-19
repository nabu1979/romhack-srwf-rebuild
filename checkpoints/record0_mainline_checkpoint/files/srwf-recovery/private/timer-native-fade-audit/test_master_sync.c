#include "../timer-layer-runtime-adapter/fixture_glue.h"
#include "layer_runtime.h"
static int unbind_runtime(void*x,uint32_t g){(void)x;(void)g;return lpr_set_bound(0);}
static int keep_bank(void*x,const struct sr_song*s,uint32_t g){(void)x;(void)s;(void)g;return 0;}
static unsigned rd16_(const uint8_t*p){return p[0]|((unsigned)p[1]<<8);}
static void check_values(unsigned voice,const struct sfl_event*e){struct svs_values v;const struct lp_player*p=lpr_player();assert(!slp_values(&p->profile,e,0,0,&v));assert(rd16_(shadow+16*voice)==v.left&&rd16_(shadow+16*voice+2)==v.right);assert(rd16_(shadow+16*voice+4)==v.pitch);assert(rd16_(shadow+16*voice+8)==v.adsr1&&rd16_(shadow+16*voice+10)==v.adsr2);}
int main(void){struct lp_player*p;struct sfl_event e;uint8_t foreign[16];unsigned i;uint32_t g;
 fixture();assert(!lpr_init((struct lp_ops){0,legacy_start,legacy_step,legacy_stop,unbind_runtime,keep_bank}));assert(!lpr_start(&bank,&songs[0],&assets[0],&native,64));p=(struct lp_player*)lpr_player();g=p->selected.generation;
 assert(!lp_step(p,g,64,0)&&calls==2);e=p->layer.notes[0].event;
 for(i=0;i<16;i++)shadow[5*16+i]=(uint8_t)(0x80+i);memcpy(foreign,shadow+5*16,16);
 wr(ctx+0x98,0x20);dirty[0]=dirty[1]=0;
 assert(!lpr_master(64,32));check_values(0,&p->layer.notes[0].event);check_values(1,&p->layer.notes[1].event);assert(!memcmp(foreign,shadow+5*16,16));
 assert(!sln_on(&p->layer,g,3,&e));assert(calls==3&&!native.fault);check_values(2,&e);
 assert(!lpr_master(0,0));assert(!rd16_(shadow)&&!rd16_(shadow+2)&&!rd16_(shadow+32)&&!rd16_(shadow+34));
 assert(!sln_on(&p->layer,g,4,&e));assert(calls==4);check_values(3,&e);assert(!rd16_(shadow+48)&&!rd16_(shadow+50));
 assert(rd16_(ctx+0x98)==0x20&&!lpr_status()->fault);assert(!lpr_stop());
 puts("held/new master PASS: candidate bit20-only snv guard, actual slp/sln/lpr calculation; master64/32 and0/0 apply identically to held and later notes; ADSR/pitch retained; unrelated voice shadow unchanged");return 0;}
