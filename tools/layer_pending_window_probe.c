/* Host-only passive layer-clock trace. No native callback/hardware/asset output. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "srwf_layer_clock.h"
#define LIMIT 100000u
static uint32_t born[LIMIT+1],born_call[LIMIT+1],window,call,ons,offs,collisions,cancels;
static uint32_t shortest=UINT32_MAX;
static int on(void*x,uint32_t g,uint32_t id,const struct sfl_event*e){
 (void)x;(void)g;(void)e;if(!id||id>LIMIT)return -1;
 born[id]=window;born_call[id]=call;ons++;return 0;
}
static void off(void*x,uint32_t g,uint32_t id){
 uint32_t d;(void)x;(void)g;if(!id||id>LIMIT)return;
 offs++;collisions+=born[id]==window;d=call-born_call[id];if(d<shortest)shortest=d;
}
static int control(void*x,uint32_t g,const struct sfl_event*e){(void)x;(void)g;(void)e;return 0;}
static void cancel(void*x,uint32_t g){(void)x;(void)g;cancels++;}
static uint32_t read32(FILE*f){unsigned char b[4];if(fread(b,1,4,f)!=4)exit(2);return b[0]|(uint32_t)b[1]<<8|(uint32_t)b[2]<<16|(uint32_t)b[3]<<24;}
int main(int argc,char**argv){
 FILE*f;uint32_t nt,loop,bytes,count,ns,firstq,i,g,phase=0,hz=60;int rc=0;
 struct srwf_source_tempo_segment *segments;unsigned char *data,*groups;
 struct srwf_source_tempo tempo;struct sfl_stream stream;struct sfl_region region={0,0};struct slc_player p;
 struct slc_silent *silent;
 struct slc_io io={0,on,off,control,cancel};
 if((argc!=2&&argc!=3)||(f=fopen(argv[1],"rb"))==0)return 2;
 if(argc==3){hz=(uint32_t)strtoul(argv[2],0,10);if(!hz||hz>1000)return 2;}
 nt=read32(f);loop=read32(f);bytes=read32(f);count=read32(f);firstq=read32(f);ns=read32(f);
 if(!nt||nt>8191||bytes>2000000||count>LIMIT||ns>LIMIT)return 2;
 segments=calloc(nt,sizeof *segments);data=malloc(bytes);groups=malloc(count?count:1);
 if(!segments||!data||!groups)return 2;
 for(i=0;i<nt;i++){segments[i].duration_ticks=read32(f);segments[i].tempo=read32(f);}
 if(fread(data,1,bytes,f)!=bytes||fread(groups,1,count,f)!=count)return 2;
 silent=ns?calloc(ns,sizeof *silent):0;if(ns&&!silent)return 2;
 for(i=0;i<ns;i++){silent[i].before_event_index=read32(f);silent[i].tick=read32(f);silent[i].duration=read32(f);silent[i].channel=(uint8_t)read32(f);silent[i].key=(uint8_t)read32(f);}
 if(fgetc(f)!=EOF)return 2;
 fclose(f);slc_init(&p);
 if(sfl_open(&stream,data,bytes,1,1,&region,1)||srwf_source_tempo_init(&tempo,segments,nt,stream.ppqn,loop,0,segments[0].duration_ticks<<8))return 2;
 rc=slc_start_source(&p,&stream,0,count?groups:0,count,0,0,silent,ns,0,0,&tempo,firstq,0,io,&g);
 while(rc==0&&p.running&&call<1000000){
  unsigned due;window++;phase+=44100;due=phase/(88*hz);phase%=88*hz;
  for(i=0;i<due&&p.running;i++){call++;rc=slc_step(&p,g,100000,0);if(rc)break;}
 }
 printf("{\"status\":%d,\"completed\":%s,\"eligible_calls\":%u,\"native_windows\":%u,\"layer_ons\":%u,\"layer_offs\":%u,\"same_window_on_off\":%u,\"shortest_gate_calls\":%u,\"cancels\":%u}\n",rc,!rc&&!p.running?"true":"false",call,window,ons,offs,collisions,shortest,cancels);
 free(segments);free(data);free(groups);free(silent);return 0;
}
