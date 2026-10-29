#include "generated/bridge_fixture.c"
#include "common_player_v2.h"
static struct lp2_player player2;static struct lp2_workspace workspace2;
static const struct sr_resident_ticket *ticket2;
static unsigned unbinds2,closes2,fail_unbind2,fail_close2,reenter2,reentries2;
static uint32_t now2;
static struct {
 struct sr_bank bank;struct sr_song songs[2];struct lp_assets assets[2];
 struct sr_resident_entry entries[2];struct slp_profile profile;
 struct slp_region rr[2];struct slp_keyfit kk[2];struct slp_bend bend;
 uint8_t velocity[1][128],ranges[1],octave[192],fns[1536],first[39],steady[39];
 struct sfl_region regions[2];struct sln_region mapping[2];struct slm_region metadata[2];
 struct srp_tables tables;struct srwf_source_tempo tempo;struct srwf_source_tempo_segment segment;
} data2;
static int unused_start2(void*c,const struct sr_song*s,uint32_t g){(void)c;(void)s;(void)g;assert(0);return -1;}
static int unused_step2(void*c,uint32_t g,unsigned b,int p){(void)c;(void)g;(void)b;(void)p;assert(0);return -1;}
static int unused_stop2(void*c,uint32_t g){(void)c;(void)g;assert(0);return -1;}
static int unbind2(void*c,uint32_t g){(void)c;(void)g;unbinds2++;return fail_unbind2?-1:0;}
static int close2(void*c,const struct sr_song*s,uint32_t g){unsigned i;(void)c;(void)s;(void)g;
 assert(unbinds2&&!player2.base.layer.bound&&!player2.base.layer.unresolved&&!native.fault);
 for(i=0;i<24;i++)assert(!native.valid[i]&&!pool.voices[i].active);
 closes2++;return fail_close2?-1:0;
}
static int32_t on2(void*c,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 if(reenter2){uint32_t g=player2.base.selected.generation;
  assert(lp2_pause(&player2,g,1)==LP_BUSY);assert(lp2_stop(&player2,g,now2)==LP_BUSY);
  assert(lp2_refresh(&player2,g,now2)==LP_BUSY);assert(lp2_step(&player2,g,100,now2)==LP_BUSY);
  assert(lp2_start(&workspace2,&player2,ticket2,&data2.bank,&data2.songs[0],&data2.assets[0],7,&native,now2)==LP_BUSY);reentries2++;
 }return on(c,owner,vab,program,key,velocity,pan);
}
static void fixture2(void){unsigned i;struct sr_resident_range range;uint8_t build[32]={1};
 uint8_t first[39]={83,70,83,67,2,0,0,0,224,1,0,0,0,0,0,0,4,0,0,0,1,0,0,0,11,0,0,0,0,16,60,100,0,0,0,16,0,0,1};
 start(100,1000);sln_cancel(&adapter,100);memset(&data2,0,sizeof data2);memset(&workspace2,0,sizeof workspace2);
 memcpy(data2.rr,rr,sizeof rr);memcpy(data2.kk,kk,sizeof kk);data2.bend=bb[0];memcpy(data2.velocity,vel,sizeof vel);
 memcpy(data2.mapping,mapping,sizeof mapping);memcpy(data2.metadata,metadata,sizeof metadata);
 memcpy(data2.octave,octave,sizeof octave);memcpy(data2.fns,fns,sizeof fns);
 data2.tables=(struct srp_tables){data2.octave,data2.fns,192,1536};
 data2.profile=(struct slp_profile){data2.rr,data2.kk,&data2.bend,(const uint8_t(*)[128])data2.velocity,data2.ranges,2,2,1,1,1};
 memcpy(data2.first,first,39);memcpy(data2.steady,first,39);data2.steady[36]=1;
 data2.segment=(struct srwf_source_tempo_segment){100,480000};
 assert(!srwf_source_tempo_init(&data2.tempo,&data2.segment,1,480,0,0,25600));
 for(i=0;i<2;i++){
  data2.songs[i]=(struct sr_song){(uint16_t)(100+i),SR_LAYER_V2,1,1,data2.first,39,&data2.profile,data2.regions,2};
  data2.assets[i].song=&data2.songs[i];data2.assets[i].steady=data2.steady;data2.assets[i].steady_size=39;
  data2.assets[i].tempo=&data2.tempo;data2.assets[i].mapping=data2.mapping;data2.assets[i].mapping_count=2;
  data2.entries[i]=(struct sr_resident_entry){&data2.songs[i],&data2.assets[i],data2.metadata,&data2.tables};
 }
 data2.bank=(struct sr_bank){data2.songs,2};
 assert(!lp2_init(&player2,(struct lp_ops){0,unused_start2,unused_step2,unused_stop2,unbind2,close2},&pool));
 range=(struct sr_resident_range){&data2,sizeof data2};
 assert(!sr_resident_boot_validate(&workspace2.base,&player2.base,&data2.bank,data2.entries,&range,1,7,SR_RESIDENT_SOURCE_PROFILE_V2,build,&ticket2));
 native.api.keyon=on2;now2=1000;
}
static uint32_t go2(unsigned song){
 assert(!lp2_start(&workspace2,&player2,ticket2,&data2.bank,&data2.songs[song],&data2.assets[song],7,&native,now2));
 assert(!player2.busy&&!workspace2.base.busy);assert(!sln_tail_mode(&player2.base.layer,1));return player2.base.selected.generation;
}
int main(int argc,char**argv){uint32_t g;unsigned i,scenario;struct slr_pool oldpool;struct slc_player oldclock;struct lp2_player oldplayer;uint8_t oldshadow[384];
 assert(argc==3);load_tables(argv[1]);scenario=(unsigned)atoi(argv[2]);fixture2();
 if(scenario==0){
  /* Every invalid admission is before pin/native calls and leaves player/pool. */
  oldplayer=player2;oldpool=pool;
  assert(lp2_start(&workspace2,&player2,ticket2,&data2.bank,&data2.songs[0],&data2.assets[0],8,&native,now2)==LP_INVALID);
  data2.metadata[0].hardware_lfo^=0x400;
  assert(lp2_start(&workspace2,&player2,ticket2,&data2.bank,&data2.songs[0],&data2.assets[0],7,&native,now2)==LP_INVALID);
  data2.metadata[0].hardware_lfo^=0x400;
  assert(!memcmp(&oldplayer,&player2,sizeof player2)&&!memcmp(&oldpool,&pool,sizeof pool)&&!calls);
  g=go2(0);assert(lp2_step(&player2,g+1,100,now2)==LP_STALE);
  assert(!lp2_pause(&player2,g,1));oldplayer=player2;oldpool=pool;
  assert(!lp2_step(&player2,g,100,now2)&&!lp2_refresh(&player2,g,now2+1));
  assert(!memcmp(&oldplayer,&player2,sizeof player2)&&!memcmp(&oldpool,&pool,sizeof pool));
  assert(!lp2_pause(&player2,g,0));reenter2=1;
  /* Poison scratch: no clock IO, bridge, profile or stream may point into it. */
  memset(&workspace2,0xa5,sizeof workspace2);
  for(i=0;i<20;i++){voice=i%24;now2=1000+i*73;assert(!lp2_step(&player2,g,100,now2));}
  assert(player2.base.clock.in_steady&&calls>1&&reentries2==calls);
  oldclock=player2.base.clock;now2++;
  assert(!lp2_refresh(&player2,g,now2)&&!memcmp(&oldclock,&player2.base.clock,sizeof oldclock));
  oldplayer=player2;oldpool=pool;memcpy(oldshadow,shadow,sizeof shadow);
  assert(lp2_refresh(&player2,g,now2-1)==LP_INVALID);
  assert(!memcmp(&oldplayer,&player2,sizeof player2)&&!memcmp(&oldpool,&pool,sizeof pool)&&!memcmp(oldshadow,shadow,sizeof shadow));
  assert(!lp2_stop(&player2,g,++now2)&&!player2.base.selected.pinned);oldpool=pool;
  memset(&workspace2,0,sizeof workspace2);g=go2(1);assert(g==2&&!memcmp(&oldpool,&pool,sizeof pool));
  voice=2;assert(!lp2_step(&player2,g,100,++now2));assert(!lp2_stop(&player2,g,++now2));
 }else if(scenario==1){
  g=go2(0);voice=0;assert(!lp2_step(&player2,g,100,now2));fail_close2=1;
  assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&player2.base.selected.pinned&&player2.base.stopped&&!player2.base.layer.bound);
  fail_close2=0;assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&!player2.base.selected.pinned&&closes2==2);
  assert(lp2_start(&workspace2,&player2,ticket2,&data2.bank,&data2.songs[1],&data2.assets[1],7,&native,now2)==LP_BUSY);
 }else if(scenario==2){
  g=go2(0);voice=0;assert(!lp2_step(&player2,g,100,now2));fail_unbind2=1;
  assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&player2.base.selected.pinned&&native.valid[0]&&!closes2);
  fail_unbind2=0;assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&!player2.base.selected.pinned&&closes2==1);
 }else if(scenario==3){
  g=go2(0);voice=0;mode=2;assert(lp2_step(&player2,g,100,now2)==LP_FAILED);
  assert(player2.base.layer.unresolved&&native.fault&&player2.base.selected.pinned);
  assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&player2.base.selected.pinned&&!closes2);
 }else if(scenario==4){
  g=go2(0);voice=0;mode=1;assert(lp2_step(&player2,g,100,now2)==LP_FAILED);
  assert(player2.base.strict.failure==LSP_EXHAUSTED&&!native.fault);
  assert(lp2_stop(&player2,g,++now2)==LP_FAILED&&!player2.base.selected.pinned);
 }else assert(0);
 printf("common-v2 scenario %u PASS calls=%u reentry=%u generation=%u\n",scenario,calls,reentries2,player2.base.selected.generation);return 0;
}
