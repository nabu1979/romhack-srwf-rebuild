/* PSF original SHA guard lives in media/bootstrap generator. Uninstalled until
 * all preimages and resident lifetime are checked. Native APIs are O32. */
#include "srwf_trial_player.h"
#include <stdint.h>
extern const uint8_t srwf_resident_score[];
extern const uint32_t srwf_resident_score_size;
extern uint8_t __bss_start[],__bss_end[];
static struct stp_player player;
static struct snv_binding native;
static struct svl_context epochs;
static struct svs_adapter shadow;
static struct sov_masks masks;
static uint32_t session;
static int active_owner=-1,active_vab=-1;
static volatile uint32_t trial_fault;
static int valid_owner(int owner){return owner>=0&&owner<5&&*(uint8_t**)(0x801501f8u+(unsigned)owner*4)!=0;}
static uint16_t rd16(const volatile uint8_t*p){return p[0]|((uint16_t)p[1]<<8);}
static uint8_t* control(void){return (uint8_t*)0x80145820u;}
extern int srwf_psf_enter_critical(void);
static int enter(void*p){(void)p;return srwf_psf_enter_critical();}
static void leave(void*p){(void)p;((void(*)(void))0x8010f69cu)();}
static int32_t keyon(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){(void)p;return ((int32_t(*)(uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t))0x800fea48u)(owner,vab,program,key,velocity,pan);}
static int trial(void){
 /* Marker follows an END-only native SEQ, outside the interpreted event data. */
 const volatile uint8_t*p=(const volatile uint8_t*)0x801a001cu;
 const volatile uint8_t*q=(const volatile uint8_t*)0x801a0008u;
 static const uint8_t seq[20]={'p','Q','E','S',0,0,0,1,0,96,7,161,32,4,2,0,255,47,0,0};
 static const uint8_t marker[8]={'S','F','T','R',1,31,0,0xa7};unsigned i;
 for(i=0;i<20;i++)if(q[i]!=seq[i])return 0;
 for(i=0;i<8;i++)if(p[i]!=marker[i])return 0;
 return 1;
}
int srwf_psf_init(void){volatile uint8_t*p;for(p=__bss_start;p<__bss_end;p++)*p=0;active_owner=active_vab=-1;stp_init(&player);svl_init(&epochs);
 if(svs_init(&shadow,(uint8_t*)0x80150a90u,1296,(uint8_t*)0x80150fc0u,384,(uint8_t*)0x80150fa0u,24)||sov_masks_init(&masks,(uint8_t*)0x80150a80u,4,(uint8_t*)0x80151188u,4))return 0;
 snv_observer_bind(&epochs);return 1;
}
/* Patches ONLY game-BGM callsites, never global library entrypoints. */
void srwf_psf_all_key_off(int unused){if(!trial())((void(*)(int))0x800fc1c8u)(unused);}
void srwf_psf_play(int owner,int mode,int loops){
 struct snv_api api={0,enter,leave,keyon};int enabled,vab,rc=-1;uint8_t*ctx;unsigned l,r;
 if(!valid_owner(owner)){trial_fault=1;return;}
 if(!trial()){((void(*)(int,int,int))0x800f9ea8u)(owner,mode,loops);return;}
 enabled=enter(0);vab=(int16_t)rd16(control()+0x14e);
 if(owner<0||owner>=5||vab<0||vab>=16||session==UINT32_MAX)goto done;
 if(stp_tick_bind(0)||player.fault)goto done;
 ctx=*(uint8_t**)(0x801501f8u+(unsigned)owner*4);if(!ctx)goto done;
 ++session;if(svl_session(&epochs,session)||svs_generation(&shadow,session)||snv_init(&native,&epochs,&shadow,masks,api,ctx,session,(uint16_t)owner,(uint16_t)vab))goto done;
 /* Tick remains unbound while immutable score validation scans all events.
  * Do not hold the audio interrupt mask over that potentially long scan. */
 if(enabled==1)leave(0);
 rc=stp_start(&player,&native,srwf_resident_score,srwf_resident_score_size);
 enabled=enter(0);if(rc){rc=-1;goto done;}
 rc=-1;
 if(ctx[0x26]!=(unsigned)vab||rd16(ctx+0x98)||rd16(ctx+0x9a)){stp_stop(&player);goto done;}
 l=rd16(control()+0x144);r=rd16(control()+0x146);if(l>127||r>127){stp_stop(&player);goto done;}
 if(stp_master(&player,l,r)||stp_tick_bind(&player)){stp_stop(&player);goto done;}
 active_owner=owner;active_vab=vab;rc=0;
 done:if(rc){trial_fault=2;active_owner=active_vab=-1;}if(enabled==1)leave(0);
}
void srwf_psf_volume(int owner,int left,int right){int enabled;
 if(!valid_owner(owner)){trial_fault=3;return;}
 enabled=enter(0);((void(*)(int,int,int))0x800fbe08u)(owner,left,right);
 if(owner==active_owner&&(left<0||right<0||stp_master(&player,(unsigned)left,(unsigned)right))){trial_fault=4;if(stp_tick_bind(0))trial_fault=5;}
 if(enabled==1)leave(0);
}
void srwf_psf_stop(int owner){int enabled;
 if(!valid_owner(owner)){trial_fault=6;return;}
 enabled=enter(0);if(owner==active_owner){if(stp_tick_bind(0))trial_fault=7;}
 /* Native owner-wide stop remains authoritative even after custom failure.
  * Preserve active identity until original Close; faulted tick emits nothing. */
 ((void(*)(int))0x800fb898u)(owner);if(enabled==1)leave(0);
}
void srwf_psf_close(int owner){int enabled;
 if(!valid_owner(owner)){trial_fault=8;return;}
 enabled=enter(0);if(owner==active_owner){if(stp_tick_bind(0))trial_fault=9;((void(*)(int))0x800fb898u)(owner);}
 ((void(*)(int))0x800f72b4u)(owner);if(owner==active_owner)active_owner=active_vab=-1;
 if(enabled==1)leave(0);
}

void srwf_psf_pause(int owner){int enabled;if(!valid_owner(owner)){trial_fault=10;return;}enabled=enter(0);if(owner==active_owner){if(stp_pause(&player,1))trial_fault=11;}else ((void(*)(int))0x800f9e54u)(owner);if(enabled==1)leave(0);}
void srwf_psf_resume(int owner){int enabled;if(!valid_owner(owner)){trial_fault=12;return;}enabled=enter(0);if(owner==active_owner){if(stp_pause(&player,0))trial_fault=13;}else ((void(*)(int))0x800fa064u)(owner);if(enabled==1)leave(0);}
