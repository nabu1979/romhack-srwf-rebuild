/* F-only static resident integration. The nominal60 callback clock is explicit,
 * not a measurement of physical SPU time. No new IRQ, Flush, or tempo policy. */
#include "common_runtime.h"
extern const struct sr_bank technical_bank;
extern const struct sr_resident_entry catalog_entries[65];
extern const uint8_t __start_srconst[],__stop_srconst[],catalog_build_id[32];
extern const uint8_t catalog_vab_admitted[65];
static struct lp2_player player;
static struct lp2_workspace workspace;
static struct slr_pool pool;
static const struct sr_resident_ticket *ticket;
static struct lpr_diagnostics status;
static void count(uint32_t*x){if(*x!=UINT32_MAX)++*x;}
static int enter(void){if(!status.initialized)return LP_INVALID;if(status.busy)return LP_BUSY;status.busy=1;return 0;}
static int leave(int r){if(!r&&status.fault)r=LP_FAILED;if(r<0&&r!=LP_STALE){status.fault=1;status.bound=0;}status.busy=0;return r;}
int lpr_init(struct lp_ops ops){struct slfo_state states[24];uint16_t words[24]={0};struct sr_resident_range range;unsigned i;
 if(status.initialized)return LP_BUSY;
 /* Explicit engine power-reset model. Never reset oscillator on song/key-on. */
 for(i=0;i<24;i++)slfo_power_reset(states+i);
 if(slr_init(&pool,0,states,words)||lp2_init(&player,ops,&pool))return LP_INVALID;
 range.base=__start_srconst;range.bytes=(uint32_t)(__stop_srconst-__start_srconst);
 if(sr_resident_boot_validate(&workspace.base,&player.base,&technical_bank,catalog_entries,&range,1,1,SR_RESIDENT_SOURCE_PROFILE_V2,catalog_build_id,&ticket))return LP_INVALID;
 status.initialized=1;status.record=UINT32_MAX;return 0;
}
int lpr_resolve(const uint8_t*q,uint32_t bytes,struct sr_resident_entry*out){
 if(!status.initialized)return SR_INVALID;
 return sr_resident_resolve(ticket,&player.base,&technical_bank,1,SR_RESIDENT_SOURCE_PROFILE_V2,q,bytes,out);
}
int lpr_start(const struct sr_resident_entry*e,struct snv_binding*n,unsigned budget){int r;unsigned record;
 if(!e||!e->song||!e->assets||!budget)return LP_INVALID;
 record=e->song->route_id;
 /* A resident descriptor is not evidence of a playable VAB. Reject all live
  * bus2/4 refusals unless separately built explicit test-only assets admit it. */
 if(record>=65||!catalog_vab_admitted[record])return LP_INVALID;
 r=enter();if(r)return r;
 if(status.bound||status.fault||player.base.selected.pinned){status.busy=0;return LP_BUSY;}
 r=lp2_start(&workspace,&player,ticket,&technical_bank,e->song,e->assets,1,n,status.at_sample);
 if(!r)r=sln_tail_mode(&player.base.layer,1);
 if(!r){status.event_budget=budget;status.record=record;status.quality_flags=player.bridge.quality_flags;}
 return leave(r);
}
int lpr_set_bound(int b){if(!status.initialized)return LP_INVALID;if(!b){status.bound=0;return 0;}if(status.busy||status.fault||player.base.fault||!player.base.active||!player.base.selected.pinned||player.base.unbound)return LP_BUSY;status.bound=1;return 0;}
int lpr_stop(void){int r=enter();if(r)return r;status.bound=0;if(!player.base.selected.pinned){status.busy=0;return status.fault?LP_FAILED:0;}r=lp2_stop(&player,player.base.selected.generation,status.at_sample);return leave(r);}
int lpr_pause(int paused){int r=enter();unsigned i;if(r)return r;if(status.fault||!player.base.selected.pinned)return leave(LP_FAILED);
 if(paused&&!player.base.paused){for(i=0;i<24;i++)if(player.base.layer.notes[i].live)sln_off(&player.base.layer,player.base.selected.generation,player.base.layer.notes[i].id);
 if(player.base.layer.fault||player.base.layer.unresolved||player.base.native->fault){player.base.fault=1;return leave(LP_FAILED);}}
 return leave(lp2_pause(&player,player.base.selected.generation,paused));
}
int lpr_master(unsigned left,unsigned right){int r=enter();if(r)return r;
 if(left>127||right>127||status.fault||!player.base.selected.pinned)return leave(LP_FAILED);
 player.base.profile.master_left=(uint16_t)left;player.base.profile.master_right=(uint16_t)right;
 return leave(lp2_refresh(&player,player.base.selected.generation,status.at_sample));
}
/* Called exactly once at every native tail, including idle/pause: oscillator
 * physical-time model continues between songs; source score fraction is held
 * across songs and pauses and advances only when actually dispatching score. */
void lpr_clock_tick(void){if(status.initialized){status.at_sample+=735;count(&status.ticks);}}
void srwf_layer_tick_dispatch(void){unsigned steps;int r;
 if(!status.bound||status.fault)return;
 if(status.busy){status.fault=1;status.bound=0;return;}
 status.busy=1;if(player.base.paused){status.busy=0;return;}
 status.source_fraction+=44100;steps=status.source_fraction/(88u*60u);status.source_fraction%=88u*60u;
 r=lp2_callback(&player,player.base.selected.generation,steps,status.event_budget,status.at_sample);
 if(!r){unsigned i;for(i=0;i<steps;i++)count(&status.source_steps);}
 (void)leave(r);
}
const struct lpr_diagnostics*lpr_status(void){return &status;}
const struct lp2_player*lpr_player(void){return &player;}
