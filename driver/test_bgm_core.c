#include "srwf_bgm_core.h"
#include <assert.h>
#include <stdio.h>

struct probe { uint32_t allowed; unsigned ons,offs,last_voice; };
static int on(void *p,unsigned voice,uint16_t note,const struct bgm_sample *s) {
    struct probe *r=p;(void)note;
    assert(voice<24 && (r->allowed&(1u<<voice)));assert(s->bytes==16);
    r->ons++;r->last_voice=voice;return BGM_OK;
}
static void off(void *p,unsigned voice) {
    struct probe *r=p;assert(voice<24 && (r->allowed&(1u<<voice)));r->offs++;
}
static const struct bgm_sample bank[]={{0x1000,16}};
#define EV(t,a,n,o) {t,a,n,o,0}
static void tests(void) {
    struct bgm_core c;struct probe p={1u<<7,0,0,0};uint32_t g,g2;
    struct bgm_backend io={&p,on,off};
    const struct bgm_event seq[]={EV(0,0,1,BGM_ON),EV(480,1,0,BGM_OFF),EV(960,0,0,BGM_END)};
    bgm_init(&c);
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
    assert(bgm_advance(&c,g,0,10)==BGM_OK && p.ons==1 && p.last_voice==7);
    assert(bgm_advance(&c,g,499999,10)==BGM_OK && p.offs==0);
    assert(bgm_advance(&c,g,1,10)==BGM_OK && p.offs==1);
    assert(bgm_advance(&c,g,500000,10)==BGM_OK && !c.running && p.offs==1);
    /* Invalid candidate must not stop/mutate the current generation. */
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
    assert(bgm_advance(&c,g,0,10)==BGM_OK);
    { struct bgm_sample bad[]={{0x1ff0,32}};unsigned offs=p.offs;
      assert(bgm_start(&c,seq,3,bad,1,0x1000,0x2000,p.allowed,480,500000,io,&g2)==BGM_INVALID);
      assert(c.running && c.generation==g && p.offs==offs); }
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g2)==BGM_OK && g2!=g);
    assert(bgm_advance(&c,g,500000,10)==BGM_STALE);
    assert(bgm_stop(&c,g)==BGM_STALE && c.running);
    assert(bgm_advance(&c,g2,0,10)==BGM_OK);
    {unsigned offs=p.offs;assert(bgm_stop(&c,g2)==BGM_OK && p.offs==offs+1);
     assert(bgm_stop(&c,g2)==BGM_OK && p.offs==offs+1);}
    /* Tempo change: first quarter 500ms, second quarter 250ms. */
    {const struct bgm_event es[]={EV(480,250000,0,BGM_TEMPO),EV(960,0,1,BGM_ON),EV(961,0,0,BGM_END)};
     unsigned ons=p.ons;
     assert(bgm_start(&c,es,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
     assert(bgm_advance(&c,g,749999,10)==BGM_OK && p.ons==ons);
     assert(bgm_advance(&c,g,1,10)==BGM_OK && p.ons==ons+1);assert(bgm_stop(&c,g)==BGM_OK);}
    /* Explicit positive-duration loop; work budget retains elapsed time. */
    {const struct bgm_event es[]={EV(0,0,2,BGM_ON),EV(240,2,0,BGM_OFF),EV(480,0,0,BGM_LOOP)};
     unsigned ons=p.ons;
     assert(bgm_start(&c,es,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
     assert(bgm_advance(&c,g,1000000,3)==BGM_MORE);
     assert(bgm_advance(&c,g,0,10)==BGM_OK && p.ons==ons+3);
     assert(bgm_stop(&c,g)==BGM_OK);}
    /* Exhausted owned voice never steals outside mask, and is explicit. */
    {const struct bgm_event es[]={EV(0,0,1,BGM_ON),EV(1,0,2,BGM_ON),EV(2,0,0,BGM_END)};
     assert(bgm_start(&c,es,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
     assert(bgm_advance(&c,g,10000,10)==BGM_NO_VOICE && c.active==p.allowed);
     assert(bgm_stop(&c,g)==BGM_OK);}
    {const struct bgm_event bad[]={EV(0,0,0,BGM_LOOP)};
     assert(bgm_start(&c,bad,1,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_INVALID);}
    {const struct bgm_event bad[]={EV(0,1,1,BGM_ON),EV(1,0,0,BGM_END)};
     assert(bgm_start(&c,bad,2,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_INVALID);}
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,1u<<24,480,500000,io,&g)==BGM_INVALID);
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,p.allowed,480,0,io,&g)==BGM_INVALID);
    assert(bgm_start(&c,seq,3,bank,1,0x1000,0x2000,p.allowed,480,500000,io,&g)==BGM_OK);
    c.budget=UINT64_MAX;
    assert(bgm_advance(&c,g,1,10)==BGM_OVERFLOW);assert(bgm_stop(&c,g)==BGM_OK);
}
int main(void) { tests();puts("BGM core synthetic ownership/timing/bounds tests passed");return 0; }
