/* Actual source clock C, synthetic callbacks only; never MMIO/native/ROM. */
#include "srwf_layer_clock.h"
#include <stdint.h>
struct trace_context {struct slc_player clock;uint32_t *rows,capacity,count,step,loops,max_gates;int error;};
static void record(struct trace_context*c,unsigned kind,uint32_t id,const struct sfl_event*e){
 uint32_t*r;if(c->clock.loops>=c->loops)return;
 if(c->count==c->capacity){c->error=1;return;}r=c->rows+12*c->count++;
 r[0]=kind;r[1]=c->step;r[2]=id;r[3]=c->clock.loops;
 r[4]=e?e->tick:0;r[5]=e?e->duration:0;r[6]=e?e->region:0;r[7]=e?e->key:0;
 r[8]=e?e->channel:0;r[9]=e?e->pitch:0;r[10]=e?e->sample:0;r[11]=e?e->program:0;
}
static int on(void*p,uint32_t g,uint32_t id,const struct sfl_event*e){struct trace_context*c=p;(void)g;record(c,1,id,e);return c->error?-1:0;}
static void off(void*p,uint32_t g,uint32_t id){(void)g;record(p,2,id,0);}
static int control(void*p,uint32_t g,const struct sfl_event*e){struct trace_context*c=p;(void)g;record(c,3,0,e);return c->error?-1:0;}
static void cancel(void*p,uint32_t g){struct trace_context*c=p;(void)g;c->error=1;}
int replay(const uint8_t*first,uint32_t first_bytes,const uint8_t*steady,uint32_t steady_bytes,
 const uint8_t*fg,uint32_t fn,const uint8_t*sg,uint32_t sn,
 const struct sfl_region*regions,uint32_t region_count,uint32_t programs,uint32_t samples,
 const struct slc_silent*fs,uint32_t fsn,const struct slc_silent*ss,uint32_t ssn,
 const struct srwf_source_tempo_segment*segments,uint32_t segment_count,uint32_t ppqn,uint32_t loop_index,uint32_t initial_note_q8,
 uint32_t loops,uint32_t*rows,uint32_t capacity,uint32_t*stats){
 struct trace_context c={0};struct sfl_stream a,b;struct srwf_source_tempo tempo;
 struct slc_io io={&c,on,off,control,cancel};uint32_t g;unsigned i;int r;
 if(!loops||loops>100||!rows||!stats)return -99;
 c.rows=rows;c.capacity=capacity;c.loops=loops;
 if(sfl_open(&a,first,first_bytes,(uint16_t)programs,(uint16_t)samples,regions,region_count)||sfl_open(&b,steady,steady_bytes,(uint16_t)programs,(uint16_t)samples,regions,region_count))return -98;
 if(srwf_source_tempo_init(&tempo,segments,segment_count,ppqn,loop_index,0,segments[0].duration_ticks<<8))return -97;
 slc_init(&c.clock);r=slc_start_source(&c.clock,&a,&b,fg,fn,sg,sn,fs,fsn,ss,ssn,&tempo,initial_note_q8,0,io,&g);if(r)return r;
 while(c.clock.loops<loops){
  if(++c.step>100000000u)return -96;r=slc_step(&c.clock,g,10000,0);if(r||c.error)return r?r:-95;
  {unsigned active=0;for(i=0;i<SLC_GATES;i++)if(c.clock.gates[i].active)active++;if(active>c.max_gates)c.max_gates=active;}
 }
 stats[0]=c.count;stats[1]=c.step;stats[2]=c.max_gates;stats[3]=c.clock.loops;return 0;
}
