#include "srwf_trial_player.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static struct svl_context epochs;static struct svs_adapter shadow_api;static struct snv_binding native;static struct stp_player player;
static uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4],context[176];static unsigned irq=1,ons,offs;
static void w(uint8_t*p,unsigned v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static unsigned r(uint8_t*p){return p[0]|(p[1]<<8);}
static int enter(void*p){unsigned old=irq;(void)p;irq=0;return (int)old;}
static void leave(void*p){(void)p;irq=1;}
static int32_t keyon(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){unsigned v,h,bit;uint8_t*z;(void)p;assert(!irq);assert(velocity==127&&pan==64);for(v=0;v<23;v++)if(records[54*v+29]!=1)break;if(v==23)return -1;srwf_native_alloc_observe(v);z=records+54*v;memset(z,0,54);z[29]=1;w(z+16,owner);w(z+24,vab);w(z+20,program);w(z+14,key);h=v<16?0:2;bit=1u<<(v&15);w(kon+h,r(kon+h)|bit);w(kof+h,r(kof+h)&~bit);ons++;return (int32_t)(1u<<v);}
int main(int argc,char**argv){FILE*f;long size;uint8_t*score,foreign_record[54],foreign_shadow[16];struct sov_masks masks;struct snv_api api={0,enter,leave,keyon};unsigned frame,fraction=0;
 assert(argc==2);f=fopen(argv[1],"rb");assert(f);assert(!fseek(f,0,SEEK_END));size=ftell(f);assert(size>28);rewind(f);score=malloc((size_t)size);assert(score);assert(fread(score,1,(size_t)size,f)==(size_t)size);fclose(f);
 svl_init(&epochs);assert(!svl_session(&epochs,1));assert(!svs_init(&shadow_api,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&shadow_api,1));assert(!sov_masks_init(&masks,kon,4,kof,4));context[0x26]=1;snv_observer_bind(&epochs);assert(!snv_init(&native,&epochs,&shadow_api,masks,api,context,1,0,1));
 records[54*23+29]=1;w(records+54*23+16,33);memset(shadow+16*23,0x55,16);memcpy(foreign_record,records+54*23,54);memcpy(foreign_shadow,shadow+16*23,16);
 stp_init(&player);assert(!stp_start(&player,&native,score,(uint32_t)size));
 for(frame=0;frame<3600;frame++){unsigned us;int rc;fraction+=1000000;us=fraction/60;fraction%=60;rc=stp_advance_us(&player,us,512);assert(rc==SFP_OK);assert(!native.fault&&irq);assert(!memcmp(foreign_record,records+54*23,54));assert(!memcmp(foreign_shadow,shadow+16*23,16));assert(!dirty[23]);/* Model normal next-tick Flush, not MMIO execution. */memset(kon,0,4);memset(kof,0,4);}
 stp_stop(&player);for(frame=0;frame<23;frame++)if(!records[54*frame+29])offs++;assert(ons==2297&&offs==23&&player.dropped==0);assert(!native.fault);printf("full score60s: %u notes, dropped=%u, stolen=%u, foreignvoice23 intact; fake native API only\n",ons,player.dropped,player.stolen);/* Restart while active must retire old voices and preserve monotonic IDs. */
 {uint32_t old_id,old_generation;unsigned before;
 assert(!stp_start(&player,&native,score,(uint32_t)size));assert(stp_advance_us(&player,500000,512)==SFP_OK);
 old_id=native.last_note;old_generation=player.generation;assert(old_id>0);before=ons;
 assert(!stp_start(&player,&native,score,(uint32_t)size));assert(player.generation>old_generation);
 for(frame=0;frame<23;frame++)assert(records[54*frame+29]==0);
 assert(stp_advance_us(&player,500000,512)==SFP_OK);assert(native.last_note>old_id&&ons>before);
 {uint32_t tick=player.clock.tick;uint64_t budget=player.clock.budget;unsigned count=ons;
 assert(!stp_pause(&player,1));assert(stp_advance_us(&player,1000000,512)==SFP_OK);assert(player.clock.tick==tick&&ons==count);
 assert(!stp_pause(&player,0));assert(stp_advance_us(&player,100000,512)==SFP_OK);assert(player.clock.tick>tick||player.clock.budget>budget);}
 assert(!stp_tick_bind(&player));srwf_native_tick_dispatch();assert(!stp_tick_bind(0));
 for(frame=0;frame<23;frame++)assert(records[54*frame+29]==0);
 assert(!memcmp(foreign_record,records+54*23,54));assert(!memcmp(foreign_shadow,shadow+16*23,16));
 printf("restart/rebind: old voices retired, generation and note IDs increase, foreign voice preserved\n");}
 free(score);return 0;
}
