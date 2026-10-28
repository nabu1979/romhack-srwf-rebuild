/* Private diagnostic. Production scheduler and ownership-mask routines linked unchanged.
 * Fake allocator picks first free voice; fake Flush clears pending masks at tick
 * entry. No DSP/audio emulation and no extracted game bytes embedded here. */
#include "srwf_stream_player.h"
#include "srwf_owned_voice.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static struct sfp_player player;
static struct svl_context lc;static struct svs_adapter sc;static struct sov_masks masks;
static unsigned char records[1296],shadow[384],dirty[24],kon[4],kof[4];
static struct {unsigned id,dispatch,loop;struct sfsc_event event;struct svl_token token;} live[24];
static unsigned dispatch,on_count,off_count,silent[4],pairs;
static void put(unsigned char*p,unsigned x){p[0]=x;p[1]=x>>8;}
static unsigned get(unsigned char*p){return p[0]|p[1]<<8;}
static int on(void*ctx,uint32_t gen,uint32_t id,const struct sfsc_event*e){
 unsigned v,h,bit;uint8_t voice,*r;struct svl_batch b={0};(void)ctx;(void)gen;
 for(v=0;v<24&&live[v].id;v++){}
 assert(v<24);voice=v;r=records+54*v;h=v<16?0:2;bit=1u<<(v&15);
 assert(!svl_observe(&lc,v,SVL_ASSIGN));memset(r,0,54);r[29]=1;put(r,1);put(r+4,1000);put(r+14,e->key);put(r+16,1);put(r+20,e->program);put(r+24,2);
 assert(!svl_prepare(&lc,&b,id,&voice,1));assert(!svl_commit(&lc,&b));assert(!svs_claim(&sc,1,v,id,1,2,e->program,e->key));
 put(kon+h,get(kon+h)|bit);put(kof+h,get(kof+h)&~bit);
 live[v].id=id;live[v].dispatch=dispatch;live[v].loop=player.loops;live[v].event=*e;live[v].token=b.tokens[0];on_count++;return 0;
}
static void off(void*ctx,uint32_t gen,uint32_t id){
 unsigned v,h,bit,before; (void)ctx;(void)gen;for(v=0;v<24&&live[v].id!=id;v++);assert(v<24);h=v<16?0:2;bit=1u<<(v&15);before=get(kon+h);
 assert(!sov_stop_locked(&lc,&sc,masks,live[v].token));
 if(live[v].dispatch==dispatch){assert(before&bit);assert(!(get(kon+h)&bit));assert(get(kof+h)&bit);pairs++;assert(live[v].loop<4);silent[live[v].loop]++;
 printf("PAIR loop=%u dispatch=%u note_id=%u source_tick=%u duration=%u key=%u sample=%u KON_before=%u KON_after=%u KOF_after=%u\n",live[v].loop,dispatch,id,live[v].event.tick,live[v].event.duration,live[v].event.key,live[v].event.sample,before,get(kon+h),get(kof+h));}
 live[v].id=0;off_count++;
}
static int control(void*c,uint32_t g,const struct sfsc_event*e){(void)c;(void)g;(void)e;return 0;}
static void cancel(void*c,uint32_t g){(void)c;(void)g;}
int main(int argc,char**argv){
 FILE*f;long size;unsigned char*data;struct sfsc_stream stream;uint32_t generation;unsigned fraction=0;int rc;struct sfp_io io={0,on,off,control,cancel};
 assert(argc==2);f=fopen(argv[1],"rb");assert(f);assert(!fseek(f,0,SEEK_END));size=ftell(f);rewind(f);data=malloc(size);assert(data&&fread(data,1,size,f)==(size_t)size);fclose(f);
 assert(!sfsc_open(&stream,data,size,12,21));sfp_init(&player);svl_init(&lc);assert(!svl_session(&lc,1));assert(!svs_init(&sc,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&sc,1));assert(!sov_masks_init(&masks,kon,4,kof,4));assert(!sfp_start(&player,&stream,1000000,io,&generation));
 while(player.loops<4){unsigned us;dispatch++;assert(dispatch<15000);memset(kon,0,4);memset(kof,0,4);fraction+=1000000;us=fraction/60;fraction%=60;rc=sfp_advance(&player,generation,us,512);assert(rc==SFP_OK);}
 printf("SUMMARY dispatches=%u on=%u off=%u pairs=%u per_loop=%u,%u,%u,%u\n",dispatch,on_count,off_count,pairs,silent[0],silent[1],silent[2],silent[3]);assert(pairs==4&&silent[0]==0&&silent[1]==2&&silent[2]==1&&silent[3]==1);free(data);return 0;
}
