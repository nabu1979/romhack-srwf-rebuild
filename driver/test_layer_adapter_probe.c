/* Private instruction-model probe only; hard-coded addresses are pinned to the
 * examined PS1 executable, never a deployable loader or installation routine. */
#include "srwf_layer_native.h"
#include "srwf_layer_clock.h"
struct svl_context probe_epochs;struct svs_adapter ps;struct snv_binding pn;
struct sln_adapter pa;struct slc_player pc;static uint8_t context[176];
static struct sln_region region;static struct sfl_region profile={0,0};
static struct srwf_source_tempo_segment segment={100,480000};
static uint32_t generation;static unsigned level=100;
static int enter(void*p){(void)p;return 0;}static void leave(void*p){(void)p;}
static int32_t keyon(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 typedef int32_t(*fn)(uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t);(void)p;return ((fn)0x800fea48)(owner,vab,program,key,velocity,pan);
}
static int values(void*p,const struct sfl_event*e,struct svs_values*v){(void)p;v->left=(uint16_t)level;v->right=200;v->pitch=e->pitch;v->adsr1=0x27ff;v->adsr2=0xcfaa;return 0;}
static int state_values(void*p,const struct sfl_event*e,uint32_t id,unsigned wheel,uint32_t phase,struct svs_values*v){
 int r=values(p,e,v);(void)id;v->pitch=(uint16_t)(v->pitch+wheel);v->left=(uint16_t)(v->left+(phase>>24));return r;
}
static int control(void*p,const struct sfl_event*e){(void)p;level=e->value;return 0;}
int probe_init(void){
 struct sov_masks masks;struct snv_api api={0,enter,leave,keyon};struct sln_values v={0,values,control};
 struct sfl_stream s;struct srwf_source_tempo t;struct slc_io io;unsigned i;
 static const uint8_t stream[39]={83,70,83,67,2,0,0,0,224,1,0,0,0,0,0,0,4,0,0,0,1,0,0,0,11,0,0,0,0,16,34,100,0,0,98,2,0,0,2};
 svl_init(&probe_epochs);if(svl_session(&probe_epochs,1))return -1;
 if(svs_init(&ps,(uint8_t*)0x80150a90,1296,(uint8_t*)0x80150fc0,384,(uint8_t*)0x80150fa0,24)||svs_generation(&ps,1))return -1;
 if(sov_masks_init(&masks,(uint8_t*)0x80150a80,4,(uint8_t*)0x80151188,4))return -1;
 context[0x26]=1;snv_observer_bind(&probe_epochs);if(snv_init(&pn,&probe_epochs,&ps,masks,api,context,1,0,1))return -1;
 for(i=0;i<16;i++)region.native_program[i]=-1;region.native_program[0]=23;region.key_high=127;
 sln_init(&pa);if(sln_tail_mode(&pa,1))return -1;slc_init(&pc);
 if(sfl_open(&s,stream,sizeof stream,1,1,&profile,1)||srwf_source_tempo_init(&t,&segment,1,480,0,0,25600))return -1;
 io.context=&pa;io.on=sln_on;io.off=sln_off;io.control=sln_control;io.cancel=sln_cancel;
 if(slc_start(&pc,&s,&s,&t,0,0,io,&generation))return -1;
 if(sln_bind(&pa,&pn,&region,1,v,generation))return -1;return sln_state_values(&pa,state_values);
}
int probe_step(void){return slc_step(&pc,generation,100,0);}
int probe_stop(void){return slc_stop(&pc,generation);}
int probe_control(void){struct sfl_event e={0};e.kind=SFL_CONTROLLER;e.controller=7;e.value=90;return sln_control(&pa,generation,&e);}

int probe_wheel(void){struct sfl_event e={0};e.kind=SFL_CONTROLLER;e.controller=1;e.value=64;return sln_control(&pa,generation,&e);}
int probe_phase(void){return sln_refresh(&pa,generation,0x02000000u);}
