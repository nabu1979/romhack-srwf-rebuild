/* Generated prefix of fixed workspace synthetic test fixture. */
/* Reuse synthetic native fixture only; production implementations linked below. */
#define main strict_fixture_tests
#include "../timer-layer-strict-policy/test_layer_strict.c"
#undef main
#include "layer_player.h"
static struct lp_player player;static struct lp_workspace workspace;
static unsigned sequence,unbound_at,stopped_at,closed_at,legacy_calls,close_fail,unbind_fail,legacy_fail,reenter;
static const struct sr_bank *reentry_bank;
static int legacy_start(void*x,const struct sr_song*s,uint32_t g){(void)x;(void)s;assert(g);legacy_calls++;if(reenter)assert(lp_start(&workspace,&player,reentry_bank,s,0,0)==LP_BUSY);return legacy_fail?-1:0;}
static int legacy_step(void*x,uint32_t g,unsigned b,int p){(void)x;(void)g;(void)b;assert(!p);legacy_calls++;return 0;}
static int legacy_stop(void*x,uint32_t g){(void)x;(void)g;assert(unbound_at);stopped_at=++sequence;return 0;}
static int unbind(void*x,uint32_t g){(void)x;(void)g;unbound_at=++sequence;return unbind_fail?-1:0;}
static int close_(void*x,const struct sr_song*s,uint32_t g){(void)x;(void)g;if(s->kind==SR_LAYER_V2)assert(!player.layer.bound&&!player.native->fault);else assert(stopped_at>unbound_at);closed_at=++sequence;return close_fail?-1:0;}
static struct slp_region rr[3];static struct slp_keyfit kk[3];static const struct slp_bend bb[1]={{0,4096}};
static uint8_t vel[1][128],ranges[1],legacy_wire[28];static struct slp_profile pp;
static struct sr_song songs[3];static struct sr_bank bank;static struct lp_assets assets[2];
static void fixture(void){unsigned i;
 setup(2,0);memset(&workspace,0,sizeof workspace);sequence=unbound_at=stopped_at=closed_at=legacy_calls=close_fail=unbind_fail=legacy_fail=reenter=0;
 for(i=0;i<128;i++)vel[0][i]=(uint8_t)(i?i:1);
 for(i=0;i<3;i++){rr[i]=(struct slp_region){0,0,0,127,0,0,7,0,0,0};kk[i]=(struct slp_keyfit){(uint16_t)i,60,0x27ff,0xcfaa};}
 pp=(struct slp_profile){rr,kk,bb,(const uint8_t(*)[128])vel,ranges,3,3,1,1,1};
 songs[0]=(struct sr_song){100,SR_LAYER_V2,1,1,wire,50,&pp,profile,3};songs[1]=songs[0];songs[1].route_id=101;
 memset(legacy_wire,0,28);memcpy(legacy_wire,"SFSC",4);w32(legacy_wire+4,1);w32(legacy_wire+8,44100);w32(legacy_wire+12,UINT32_MAX);
 songs[2]=(struct sr_song){31,SR_LEGACY_V1,12,21,legacy_wire,28,0,0,0};bank=(struct sr_bank){songs,3};
 memset(assets,0,sizeof assets);for(i=0;i<2;i++){assets[i].song=&songs[i];assets[i].first_groups=groups;assets[i].first_count=2;assets[i].tempo=&tempo;assets[i].mapping=regions;assets[i].mapping_count=3;}
 assert(!lp_init(&player,(struct lp_ops){0,legacy_start,legacy_step,legacy_stop,unbind,close_}));assert(!sr_validate(&bank));
}
