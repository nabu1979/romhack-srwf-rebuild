#include "layer_runtime.h"
static struct lp_player player;
static struct lp_workspace workspace;
static struct lpr_diagnostics status;
static void count(uint32_t*x){if(*x!=UINT32_MAX)++*x;}
static int enter(void){if(!status.initialized)return LP_INVALID;if(status.busy)return LP_BUSY;status.busy=1;return 0;}
static int leave(int r){if(!r&&status.fault)r=LP_FAILED;if(r<0&&r!=LP_STALE){status.fault=1;status.bound=0;}status.busy=0;return r;}
int lpr_init(struct lp_ops ops){int r;if(status.initialized)return LP_BUSY;r=lp_init(&player,ops);if(r)return r;status.initialized=1;return 0;}
int lpr_start(const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,struct snv_binding*n,unsigned budget){int r;
 if(!budget||!s||s->kind!=SR_LAYER_V2)return LP_INVALID;
 r=enter();if(r)return r;
 if(status.bound||status.fault||player.selected.pinned){status.busy=0;return LP_BUSY;}
 r=lp_start(&workspace,&player,b,s,a,n);
 if(!r){status.phase=status.tick_fraction=status.source_fraction=0;status.event_budget=budget;status.bound=0;}
 return leave(r);
}
int lpr_set_bound(int b){if(!status.initialized)return LP_INVALID;if(!b){status.bound=0;return 0;}if(status.busy||status.fault||player.fault||!player.active||!player.selected.pinned||player.unbound)return LP_BUSY;status.bound=1;return 0;}
int lpr_stop(void){int r=enter();if(r)return r;status.bound=0;if(!player.selected.pinned){status.busy=0;return status.fault?LP_FAILED:0;}r=lp_stop(&player,player.selected.generation);if(!r&&status.fault)r=LP_FAILED;return leave(r);}
int lpr_pause(int paused){int r=enter();unsigned i;if(r)return r;
 if(status.fault||!player.selected.pinned)return leave(LP_FAILED);
 /* Match stp_pause: retire only known held voices on transition to pause;
  * preserve clock gates/countdowns. Resume never recreates held notes. */
 if(paused&&!player.paused){for(i=0;i<24;i++)if(player.layer.notes[i].live)sln_off(&player.layer,player.selected.generation,player.layer.notes[i].id);
  if(player.layer.fault||player.layer.unresolved||player.native->fault){player.fault=1;return leave(LP_FAILED);}}
 r=lp_pause(&player,player.selected.generation,paused);return leave(r);
}
int lpr_master(unsigned left,unsigned right){int r=enter();if(r)return r;
 if(left>127||right>127||status.fault||!player.selected.pinned)return leave(LP_FAILED);
 player.profile.master_left=(uint16_t)left;player.profile.master_right=(uint16_t)right;
 r=sln_refresh(&player.layer,player.selected.generation,status.phase);if(r)player.fault=1;return leave(r?LP_FAILED:0);
}
void srwf_native_tick_dispatch(void){unsigned us,steps,i;int r;
 if(!status.bound||status.fault)return;
 if(status.busy){status.fault=1;status.bound=0;return;}
 status.busy=1;count(&status.ticks);
 /* Same accepted nominal60 dispatch microsecond remainder and LFO phase.
  * The source clock itself has one update per88 samples, not one per IRQ. */
 status.tick_fraction+=1000000;us=status.tick_fraction/60;status.tick_fraction%=60;
 if(player.paused){status.busy=0;return;}
 status.phase+=us*26415u;
 status.source_fraction+=44100;steps=status.source_fraction/(88u*60u);status.source_fraction%=88u*60u;
 for(i=0;i<steps;i++){
  r=lp_step(&player,player.selected.generation,status.event_budget,status.phase);
  if(r||status.fault){(void)leave(r?r:LP_FAILED);return;}
  count(&status.source_steps);
 }
 status.busy=0;
}
const struct lpr_diagnostics*lpr_status(void){return &status;}
const struct lp_player*lpr_player(void){return &player;}
