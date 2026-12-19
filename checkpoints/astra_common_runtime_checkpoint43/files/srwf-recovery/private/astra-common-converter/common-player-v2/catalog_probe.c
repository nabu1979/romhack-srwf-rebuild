#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "common_player_v2.h"
extern const struct sr_bank technical_bank;
extern const struct sr_resident_entry catalog_entries[65];
extern const unsigned char __start_srconst[],__stop_srconst[];
static struct lp2_player player;static struct lp2_workspace work;
static struct slr_pool pool;static struct svl_context leases;static struct svs_adapter shadows;static struct snv_binding native;
static unsigned char records[1296],shadow[384],dirty[24],kon[4],kof[4],context[176];
static unsigned calls,closes;static uint32_t now;
static void wr(unsigned char*p,unsigned x){p[0]=(unsigned char)x;p[1]=(unsigned char)(x>>8);}
static int enter(void*c){(void)c;return 1;}static void leave(void*c){(void)c;}
static int32_t on(void*c,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 unsigned v=calls++%24;unsigned char*r=records+v*54;(void)c;assert(velocity==127&&pan==64);
 srwf_native_alloc_observe(v);memset(r,0,54);r[29]=1;wr(r+16,owner);wr(r+24,vab);wr(r+20,program);wr(r+14,key);
 return (int32_t)(1u<<v);
}
static int no_start(void*c,const struct sr_song*s,uint32_t g){(void)c;(void)s;(void)g;assert(0);return -1;}
static int no_step(void*c,uint32_t g,unsigned b,int p){(void)c;(void)g;(void)b;(void)p;assert(0);return -1;}
static int no_stop(void*c,uint32_t g){(void)c;(void)g;assert(0);return -1;}
static int unbind(void*c,uint32_t g){(void)c;(void)g;return 0;}
static int close_(void*c,const struct sr_song*s,uint32_t g){unsigned i;(void)c;(void)s;(void)g;
 assert(!player.base.layer.bound&&!native.fault&&!player.base.layer.unresolved);
 for(i=0;i<24;i++)assert(!native.valid[i]&&!pool.voices[i].active);closes++;return 0;
}
int main(void){unsigned r,i,steps,total_steps=0,first_calls;uint32_t g;
 struct slfo_state initial[24];uint16_t words[24]={0};struct sov_masks masks;
 struct snv_api api={0,enter,leave,on};struct sr_resident_range range;
 const struct sr_resident_ticket*ticket=0;uint8_t build[32]={0x65};
 for(i=0;i<24;i++){initial[i].counter=(uint8_t)(i*11);initial[i].timer=(uint16_t)(i+1);}
 assert(!slr_init(&pool,0,initial,words));svl_init(&leases);assert(!svl_session(&leases,1));
 assert(!svs_init(&shadows,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&shadows,1));
 assert(!sov_masks_init(&masks,kon,4,kof,4));context[0x26]=1;snv_observer_bind(&leases);
 assert(!snv_init(&native,&leases,&shadows,masks,api,context,1,2,1));
 assert(!lp2_init(&player,(struct lp_ops){0,no_start,no_step,no_stop,unbind,close_},&pool));
 range.base=__start_srconst;range.bytes=(uint32_t)(__stop_srconst-__start_srconst);
 assert(!sr_resident_boot_validate(&work.base,&player.base,&technical_bank,catalog_entries,&range,1,1,SR_RESIDENT_SOURCE_PROFILE_V2,build,&ticket));
 assert(technical_bank.count==65);
 for(r=0;r<65;r++){
  const struct sr_resident_entry*e=catalog_entries+r;first_calls=calls;
  assert(!lp2_start(&work,&player,ticket,&technical_bank,e->song,e->assets,1,&native,now));g=player.base.selected.generation;
  assert(g==r+1&&!sln_tail_mode(&player.base.layer,1));
  for(steps=0;steps<5000;steps++){
   now+=88;assert(!lp2_step(&player,g,10000,now));
   if(calls>first_calls)break;
  }
  assert(steps<5000);total_steps+=steps+1;
  /* Independence of modulation refresh and score progression. */
  {struct slc_player before=player.base.clock;assert(!lp2_refresh(&player,g,++now));assert(!memcmp(&before,&player.base.clock,sizeof before));}
  assert(!lp2_stop(&player,g,++now)&&!player.base.selected.pinned);
  printf("{\"record\":%u,\"generation\":%u,\"source_steps_to_first_onset\":%u,\"native_onsets\":%u,\"quality_flags\":%u}\n",r,g,steps+1,calls-first_calls,player.bridge.quality_flags);
 }
 assert(closes==65);printf("{\"status\":\"PASS\",\"registrations\":65,\"starts_and_closes\":65,\"native_onsets\":%u,\"source_steps\":%u,\"immutable_host_section_bytes\":%u}\n",calls,total_steps,range.bytes);return 0;
}
