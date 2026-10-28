#include "srwf_layer_clock.h"
#include <limits.h>
static void zero(void *p,unsigned n){volatile uint8_t *b=p;while(n--)*b++=0;}
void slc_init(struct slc_player *p){if(p){zero(p,(unsigned)sizeof *p);p->magic=SLC_MAGIC;}}
static int fail(struct slc_player *p,int code){unsigned i;p->running=0;for(i=0;i<SLC_GATES;i++)p->gates[i].active=0;p->io.cancel(p->io.context,p->generation);return code;}
int slc_stop(struct slc_player *p,uint32_t g){
 if(!p||p->magic!=SLC_MAGIC)return SLC_INVALID;
 if(g!=p->generation)return SLC_STALE;
 if(p->running)(void)fail(p,SLC_OK);
 return SLC_OK;
}
static int checked(struct sfl_stream *out,const struct sfl_stream *s,int steady){
 struct sfl_cursor c;struct sfl_event e;int r;
 if(!s||sfl_open(out,s->data,s->size,s->programs,s->samples,s->regions,s->region_count)||
    !out->count||out->loop_start==UINT32_MAX||out->end_tick>0x7fffffu)return 0;
 sfl_begin(&c);
 while((r=sfl_next(out,&c,&e))==SFL_EVENT)
  if(e.kind==SFL_TEMPO||(steady&&e.tick<out->loop_start)||
     (e.kind==SFL_NOTE&&e.duration>0x7fffffu))return 0;
 return r==SFL_END;
}
static int load(struct slc_player *p){
 const struct sfl_stream *s=p->in_steady?&p->steady:&p->first;
 int r=sfl_next(s,&p->cursor,&p->next);int64_t total;
 if(r==SFL_ERROR)return 0;
 p->boundary=(uint8_t)(r==SFL_END);
 total=(int64_t)p->remaining_q8+((int64_t)(p->boundary?s->end_tick:p->next.tick)-p->last_tick)*256;
 if(total<INT32_MIN||total>INT32_MAX)return 0;
 p->remaining_q8=(int32_t)total;
 return 1;
}
int slc_start(struct slc_player *p,const struct sfl_stream *first,const struct sfl_stream *steady,
 const struct srwf_source_tempo *tempo,uint32_t initial_note_q8,uint32_t initial_id,
 struct slc_io io,uint32_t *g){
 struct slc_player n;uint32_t i;
 if(!p||p->magic!=SLC_MAGIC||!g||!tempo||initial_note_q8>INT32_MAX||initial_id<p->id||
    p->generation==UINT32_MAX||!io.on||!io.off||!io.control||!io.cancel)return SLC_INVALID;
 slc_init(&n);
 if(!checked(&n.first,first,0)||!checked(&n.steady,steady,1)||
    n.first.ppqn!=n.steady.ppqn||n.first.end_tick!=n.steady.end_tick||
    n.first.loop_start!=n.steady.loop_start||n.first.programs!=n.steady.programs||
    n.first.samples!=n.steady.samples||n.first.region_count!=n.steady.region_count||
    tempo->ppqn!=n.first.ppqn)return SLC_INVALID;
 for(i=0;i<n.first.region_count;i++)
  if(n.first.regions[i].program!=n.steady.regions[i].program||n.first.regions[i].sample!=n.steady.regions[i].sample)return SLC_INVALID;
 if(srwf_source_tempo_init(&n.tempo,tempo->segments,tempo->count,tempo->ppqn,
    tempo->loop_index,tempo->current_index,tempo->remaining_q8)||n.tempo.increment_q8!=tempo->increment_q8)return SLC_INVALID;
 n.io=io;n.generation=p->generation+1;n.id=initial_id;n.running=1;n.remaining_q8=(int32_t)initial_note_q8;
 sfl_begin(&n.cursor);
 if(sfl_next(&n.first,&n.cursor,&n.next)!=SFL_EVENT)return SLC_INVALID;
 if(p->running)(void)slc_stop(p,p->generation);
 *p=n;*g=n.generation;return SLC_OK;
}
int slc_step(struct slc_player *p,uint32_t g,unsigned budget,int paused){
 struct srwf_source_tempo_result tr;unsigned i;int64_t value;
 if(!p||p->magic!=SLC_MAGIC)return SLC_INVALID;
 if(g!=p->generation)return SLC_STALE;
 if(!p->running||paused)return SLC_OK;
 if(!budget||budget>100000)return SLC_INVALID;
 for(i=0;i<SLC_GATES;i++)if(p->gates[i].active){
  value=(int64_t)p->gates[i].remaining_q8-p->tempo.increment_q8;
  if(value<=0){p->gates[i].active=0;p->io.off(p->io.context,g,p->gates[i].id);}
  else p->gates[i].remaining_q8=(int32_t)value;
 }
 if(srwf_source_tempo_step(&p->tempo,&tr))return fail(p,SLC_INVALID);
 value=(int64_t)p->remaining_q8-tr.note_path_increment_q8;
 if(value<INT32_MIN)return fail(p,SLC_OVERFLOW);
 p->remaining_q8=(int32_t)value;
 while(p->remaining_q8<=0){
  if(!budget--)return fail(p,SLC_BUDGET);
  if(p->boundary){
   if(p->loops==UINT32_MAX)return fail(p,SLC_OVERFLOW);
   p->loops++;p->in_steady=1;p->last_tick=p->steady.loop_start;sfl_begin(&p->cursor);
   if(!load(p))return fail(p,SLC_INVALID);
   continue;
  }
  if(p->next.kind==SFL_NOTE){
   for(i=0;i<SLC_GATES;i++)if(!p->gates[i].active)break;
   if(i==SLC_GATES)return fail(p,SLC_CAPACITY);
   if(p->id==UINT32_MAX)return fail(p,SLC_OVERFLOW);
   value=(int64_t)p->next.duration*256+p->remaining_q8;
   if(value<INT32_MIN||value>INT32_MAX)return fail(p,SLC_OVERFLOW);
   p->id++;
   if(p->io.on(p->io.context,g,p->id,&p->next)<0)return fail(p,SLC_CALLBACK);
   p->gates[i].id=p->id;p->gates[i].remaining_q8=(int32_t)value;p->gates[i].active=1;
  }else if(p->io.control(p->io.context,g,&p->next))return fail(p,SLC_CALLBACK);
  p->last_tick=p->next.tick;
  if(!load(p))return fail(p,SLC_INVALID);
 }
 return SLC_OK;
}
