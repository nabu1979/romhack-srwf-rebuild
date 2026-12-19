/* PSF original SHA guard lives in media/bootstrap generator. Uninstalled until
 * all preimages and resident lifetime are checked. Native APIs are O32. */
#include "layer_runtime.h"
#include "srwf_owned_voice.h"
#include <stdint.h>
#include "song_route.h"
extern const struct sr_song record0_song;
extern const struct sr_bank record0_bank;
extern struct lp_assets record0_assets;
extern int record0_assets_init(void);
extern uint8_t __bss_start[],__bss_end[];

static struct snv_binding native;
static struct svl_context epochs;
static struct svs_adapter shadow;
static struct sov_masks masks;
static uint32_t session;
static int active_owner=-1,active_vab=-1;
static volatile uint32_t trial_fault;
static int custom_active;
static int valid_owner(int owner){return owner>=0&&owner<5&&*(uint8_t**)(0x801501f8u+(unsigned)owner*4)!=0;}
static uint16_t rd16(const volatile uint8_t*p){return p[0]|((uint16_t)p[1]<<8);}
static uint8_t* control(void){return (uint8_t*)0x80145820u;}
extern int srwf_psf_enter_critical(void);
static int enter(void*p){(void)p;return srwf_psf_enter_critical();}
static void leave(void*p){(void)p;((void(*)(void))0x8010f69cu)();}
static int32_t keyon(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){(void)p;return ((int32_t(*)(uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t))0x800fea48u)(owner,vab,program,key,velocity,pan);}
/* Static resident lifetime: descriptor/score never unload while executable lives.
 * Existing v007 marker is preserved; no new second-song mapping is invented. */
static int legacy_start(void*c,const struct sr_song*s,uint32_t g){(void)c;(void)s;(void)g;return -1;}
static int legacy_step(void*c,uint32_t g,unsigned b,int p){(void)c;(void)g;(void)b;(void)p;return -1;}
static int legacy_stop(void*c,uint32_t g){(void)c;(void)g;return -1;}
static int unbind(void*c,uint32_t g){(void)c;(void)g;lpr_set_bound(0);return 0;}
/* Sample data stays in native VAB until original game Close, never unloaded by this callback. */
static int retain_bank(void*c,const struct sr_song*s,uint32_t g){(void)c;(void)s;(void)g;return 0;}
static int routes_ready;
static int route(const struct sr_song **out){
 if(!routes_ready)return SR_INVALID;
 return sr_resolve(&record0_bank,(const uint8_t*)0x801a0008u,28,out);
}

int srwf_psf_init(void){volatile uint8_t*p;for(p=__bss_start;p<__bss_end;p++)*p=0;active_owner=active_vab=-1;svl_init(&epochs);
 if(svs_init(&shadow,(uint8_t*)0x80150a90u,1296,(uint8_t*)0x80150fc0u,384,(uint8_t*)0x80150fa0u,24)||sov_masks_init(&masks,(uint8_t*)0x80150a80u,4,(uint8_t*)0x80151188u,4))return 0;
 snv_observer_bind(&epochs);
 {struct lp_ops ops={0,legacy_start,legacy_step,legacy_stop,unbind,retain_bank};
 if(lpr_init(ops)||record0_assets_init())return 0;}
 routes_ready=sr_validate(&record0_bank)==0;return routes_ready;
}
/* Patches ONLY game-BGM callsites, never global library entrypoints. */
void srwf_psf_all_key_off(int unused){const struct sr_song*d=0;if(route(&d)==SR_NATIVE)((void(*)(int))0x800fc1c8u)(unused);}
void srwf_psf_play_impl(int owner,int mode,int loops){
 const struct sr_song*selected=0;int selection;
 struct snv_api api={0,enter,leave,keyon};int enabled,vab,rc=-1;uint8_t*ctx;unsigned l,r;
 if(!valid_owner(owner)){trial_fault=1;return;}
 selection=route(&selected);
 if(selection==SR_NATIVE){
  if(owner==active_owner){enabled=enter(0);lpr_set_bound(0);if(lpr_stop())trial_fault=14;else active_owner=active_vab=-1;custom_active=0;((void(*)(int))0x800fb898u)(owner);if(enabled==1)leave(0);}
  ((void(*)(int,int,int))0x800f9ea8u)(owner,mode,loops);return;
 }
 if(selection!=SR_SELECTED||selected->kind!=SR_LAYER_V2){
  /* Recognized bad custom route must not continue the prior custom player or
   * feed END-only custom content to native Play. Retain owner for Stop/Close. */
  enabled=enter(0);lpr_set_bound(0);trial_fault=12;if(enabled==1)leave(0);return;
 }
 enabled=enter(0);vab=(int16_t)rd16(control()+0x14e);
 if(owner<0||owner>=5||vab<0||vab>=16||session==UINT32_MAX)goto done;
 lpr_set_bound(0);if(lpr_stop())goto done;
 ctx=*(uint8_t**)(0x801501f8u+(unsigned)owner*4);if(!ctx)goto done;
 ++session;if(svl_session(&epochs,session)||svs_generation(&shadow,session)||snv_init(&native,&epochs,&shadow,masks,api,ctx,session,(uint16_t)owner,(uint16_t)vab))goto done;
 /* Tick remains unbound while immutable score validation scans all events.
  * Do not hold the audio interrupt mask over that potentially long scan. */
 if(enabled==1)leave(0);
 rc=lpr_start(&record0_bank,selected,&record0_assets,&native,64);
 enabled=enter(0);if(rc){rc=-1;goto done;}
 rc=-1;
 if(ctx[0x26]!=(unsigned)vab||rd16(ctx+0x98)||rd16(ctx+0x9a)){(void)lpr_stop();goto done;}
 l=rd16(control()+0x144);r=rd16(control()+0x146);if(l>127||r>127){(void)lpr_stop();goto done;}
 if(lpr_master(l,r)){(void)lpr_stop();goto done;}
 if(lpr_set_bound(1)){(void)lpr_stop();goto done;}active_owner=owner;active_vab=vab;custom_active=1;rc=0;
 done:if(rc){trial_fault=2;}if(enabled==1)leave(0);
}
void srwf_psf_volume(int owner,int left,int right){int enabled;
 if(!valid_owner(owner)){trial_fault=3;return;}
 enabled=enter(0);((void(*)(int,int,int))0x800fbe08u)(owner,left,right);
 if(custom_active&&owner==active_owner&&(left<0||right<0||lpr_master((unsigned)left,(unsigned)right))){trial_fault=4;lpr_set_bound(0);}
 if(enabled==1)leave(0);
}
void srwf_psf_stop(int owner){int enabled;
 if(!valid_owner(owner)){trial_fault=6;return;}
 enabled=enter(0);if(owner==active_owner){if(lpr_stop())trial_fault=7;}
 /* Native owner-wide stop remains authoritative even after custom failure.
  * Preserve active identity until original Close; faulted tick emits nothing. */
 ((void(*)(int))0x800fb898u)(owner);if(enabled==1)leave(0);
}
void srwf_psf_close(int owner){int enabled;
 if(!valid_owner(owner)){trial_fault=8;return;}
 enabled=enter(0);if(owner==active_owner){if(lpr_stop())trial_fault=9;((void(*)(int))0x800fb898u)(owner);}
 ((void(*)(int))0x800f72b4u)(owner);if(owner==active_owner){active_owner=active_vab=-1;custom_active=0;}
 if(enabled==1)leave(0);
}

void srwf_psf_pause(int owner){int enabled;if(!valid_owner(owner)){trial_fault=10;return;}enabled=enter(0);if(custom_active&&owner==active_owner){if(lpr_pause(1))trial_fault=11;}else ((void(*)(int))0x800f9e54u)(owner);if(enabled==1)leave(0);}
void srwf_psf_resume(int owner){int enabled;if(!valid_owner(owner)){trial_fault=12;return;}enabled=enter(0);if(custom_active&&owner==active_owner){if(lpr_pause(0))trial_fault=13;}else ((void(*)(int))0x800fa064u)(owner);if(enabled==1)leave(0);}


/* Original tick has already skipped this END-only context (bit0 remains zero).
 * Service ONLY its known volume-ramp command once at the original 60 Hz tail.
 * Never enter the native score parser or clear command bits speculatively. */
extern void srwf_layer_tick_dispatch(void);
void srwf_native_tick_dispatch(void){
 uint8_t *ctx;uint32_t flags;unsigned l,r;
 if(!lpr_status()->bound||lpr_status()->fault)return;
 if(!custom_active||!valid_owner(active_owner)){trial_fault=15;lpr_set_bound(0);return;}
 ctx=*(uint8_t**)(0x801501f8u+(unsigned)active_owner*4);
 flags=(uint32_t)rd16(ctx+0x98)|((uint32_t)rd16(ctx+0x9a)<<16);
 if(ctx!=native.seq_context||ctx[0x26]!=active_vab||(flags&~0x20u)){trial_fault=15;lpr_set_bound(0);return;}
 if(flags&0x20u){
  ((void(*)(int,int))0x800fabe8u)(active_owner,0);
  l=rd16(ctx+0x5c);r=rd16(ctx+0x5e);
  if(l>127||r>127||lpr_master(l,r)){trial_fault=16;lpr_set_bound(0);return;}
 }
 srwf_layer_tick_dispatch();
}
