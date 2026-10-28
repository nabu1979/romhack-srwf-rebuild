#include "srwf_layer_clock.h"
#include <limits.h>
static void zero(void *p,unsigned n){volatile uint8_t *b=p;while(n--)*b++=0;}
void slc_init(struct slc_player *p){if(p){zero(p,(unsigned)sizeof *p);p->magic=SLC_MAGIC;}}
static int fail(struct slc_player *p,int code){unsigned i;p->running=0;p->retired=1;for(i=0;i<SLC_GATES;i++)p->gates[i].active=0;p->io.cancel(p->io.context,p->generation);return code;}
int slc_stop(struct slc_player *p,uint32_t g){
 if(!p||p->magic!=SLC_MAGIC)return SLC_INVALID;
 if(g!=p->generation)return SLC_STALE;
 if(p->generation&&!p->retired)(void)fail(p,SLC_OK);
 return SLC_OK;
}
static int checked(struct sfl_stream *out,const struct sfl_stream *s,int steady){
 struct sfl_cursor c;struct sfl_event e;int r;
 if(!s||sfl_open(out,s->data,s->size,s->programs,s->samples,s->regions,s->region_count)||
    out->end_tick>0x7fffffu)return 0;
 sfl_begin(&c);
 while((r=sfl_next(out,&c,&e))==SFL_EVENT)
  if(e.kind==SFL_TEMPO||(steady&&e.tick<out->loop_start)||
     (e.kind==SFL_NOTE&&e.duration>0x7fffffu))return 0;
 return r==SFL_END;
}
static int load(struct slc_player *p){
 const struct sfl_stream *s=p->in_steady?&p->steady:&p->first;
 const struct slc_silent *sil=p->in_steady?p->steady_silent:p->first_silent;
 uint32_t count=p->in_steady?p->steady_silent_count:p->first_silent_count,index;
 int r;int64_t total;
 if(!p->wire_ready){
  r=sfl_next(s,&p->cursor,&p->wire_next);if(r==SFL_ERROR)return 0;
  p->wire_ready=(uint8_t)(r==SFL_EVENT);
 }
 index=p->wire_ready?p->cursor.index-1:s->count;
 p->boundary=0;p->next_silent=0;
 if(p->silent_index<count&&sil[p->silent_index].before_event_index==index){
  const struct slc_silent *x=&sil[p->silent_index++];
  zero(&p->next,(unsigned)sizeof p->next);p->next.tick=x->tick;p->next.duration=x->duration;
  p->next.channel=x->channel;p->next.key=x->key;p->next_silent=1;
 }else if(p->wire_ready){p->next=p->wire_next;p->wire_ready=0;}
 else p->boundary=1;
 total=(int64_t)p->remaining_q8+((int64_t)(p->boundary?(s->loop_start==UINT32_MAX?p->last_tick:s->end_tick):p->next.tick)-p->last_tick)*256;
 if(total<INT32_MIN||total>INT32_MAX)return 0;
 p->remaining_q8=(int32_t)total;
 return 1;
}
static int groups_ok(const struct sfl_stream *s,const uint8_t *sizes,uint32_t count){
 struct sfl_cursor c;struct sfl_event e,head={0};uint32_t index=0;unsigned left=0;int r;
 if(!sizes)return count==0;
 if(count!=s->count)return 0;
 sfl_begin(&c);
 while((r=sfl_next(s,&c,&e))==SFL_EVENT){
  unsigned size=sizes[index++];
  if(left){
   if(size||e.kind!=SFL_NOTE||e.tick!=head.tick||e.channel!=head.channel||e.key!=head.key||
      e.velocity!=head.velocity||e.program!=head.program||e.duration!=head.duration)return 0;
   left--;
  }else if(e.kind==SFL_NOTE){if(!size||size>32)return 0;head=e;left=size-1;}
  else if(size)return 0;
 }
 return r==SFL_END&&!left;
}
static int silent_ok(const struct sfl_stream *s,const uint8_t *groups,const struct slc_silent *sil,uint32_t count,int steady){
 struct sfl_cursor c;struct sfl_event e;uint32_t index=0,j=0,last=0;unsigned left=0;int r;
 if(!count)return sil==0;
 if(!sil||count>100000)return 0;
 sfl_begin(&c);
 do{
  r=sfl_next(s,&c,&e);if(r==SFL_ERROR)return 0;
  while(j<count&&sil[j].before_event_index==index){
   const struct slc_silent *x=&sil[j++];
   if(left||x->tick<last||x->tick>(r==SFL_EVENT?e.tick:s->end_tick)||
      (steady&&x->tick<s->loop_start)||!x->duration||x->duration>0x7fffffu||x->channel>=16||x->key>127)return 0;
   last=x->tick;
  }
  if(r==SFL_EVENT){
   if(left)left--;else if(e.kind==SFL_NOTE)left=(groups?groups[index]:1)-1;
   last=e.tick;index++;
  }
 }while(r==SFL_EVENT);
 return j==count;
}
int slc_start_source(struct slc_player *p,const struct sfl_stream *first,const struct sfl_stream *steady,
 const uint8_t *first_groups,uint32_t first_count,const uint8_t *steady_groups,uint32_t steady_count,
 const struct slc_silent *first_silent,uint32_t first_silent_count,const struct slc_silent *steady_silent,uint32_t steady_silent_count,
 const struct srwf_source_tempo *tempo,uint32_t initial_note_q8,uint32_t initial_id,
 struct slc_io io,uint32_t *g){
 struct slc_player n;uint32_t i;
 if(!p||p->magic!=SLC_MAGIC||!g||!tempo||initial_note_q8>INT32_MAX||initial_id<p->id||
    p->generation==UINT32_MAX||!io.on||!io.off||!io.control||!io.cancel)return SLC_INVALID;
 slc_init(&n);
 if(!checked(&n.first,first,0)||tempo->ppqn!=n.first.ppqn)return SLC_INVALID;
 if(n.first.loop_start==UINT32_MAX){if(steady)return SLC_INVALID;}
 else {
  if(!n.first.count||!checked(&n.steady,steady,1)||!n.steady.count||
     n.first.ppqn!=n.steady.ppqn||n.first.end_tick!=n.steady.end_tick||
     n.first.loop_start!=n.steady.loop_start||n.first.programs!=n.steady.programs||
     n.first.samples!=n.steady.samples||n.first.region_count!=n.steady.region_count)return SLC_INVALID;
  for(i=0;i<n.first.region_count;i++)
   if(n.first.regions[i].program!=n.steady.regions[i].program||n.first.regions[i].sample!=n.steady.regions[i].sample)return SLC_INVALID;
 }
 if(!groups_ok(&n.first,first_groups,first_count)||
    (steady&&!groups_ok(&n.steady,steady_groups,steady_count))||
    (!steady&&(steady_groups||steady_count))||
    (steady&&((first_groups==0)!=(steady_groups==0))))return SLC_INVALID;
 if(!silent_ok(&n.first,first_groups,first_silent,first_silent_count,0)||
    (steady&&!silent_ok(&n.steady,steady_groups,steady_silent,steady_silent_count,1))||
    (!steady&&(steady_silent||steady_silent_count)))return SLC_INVALID;
 n.first_groups=first_groups;n.steady_groups=steady_groups;n.grouped=(uint8_t)(first_groups!=0||first_silent_count||steady_silent_count);
 n.first_silent=first_silent;n.first_silent_count=first_silent_count;n.steady_silent=steady_silent;n.steady_silent_count=steady_silent_count;
 if(srwf_source_tempo_init(&n.tempo,tempo->segments,tempo->count,tempo->ppqn,
    tempo->loop_index,tempo->current_index,tempo->remaining_q8)||n.tempo.increment_q8!=tempo->increment_q8)return SLC_INVALID;
 n.io=io;n.generation=p->generation+1;n.id=initial_id;n.running=1;n.remaining_q8=(int32_t)initial_note_q8;
 sfl_begin(&n.cursor);
 n.remaining_q8=0;if(!load(&n))return SLC_INVALID;n.remaining_q8=(int32_t)initial_note_q8;
 if(p->generation&&!p->retired)(void)slc_stop(p,p->generation);
 *p=n;*g=n.generation;return SLC_OK;
}
int slc_start_grouped(struct slc_player *p,const struct sfl_stream *a,const struct sfl_stream *b,
 const uint8_t *ag,uint32_t an,const uint8_t *bg,uint32_t bn,const struct srwf_source_tempo *t,
 uint32_t q,uint32_t id,struct slc_io io,uint32_t *g){
 return slc_start_source(p,a,b,ag,an,bg,bn,0,0,0,0,t,q,id,io,g);
}
int slc_start(struct slc_player *p,const struct sfl_stream *a,const struct sfl_stream *b,
 const struct srwf_source_tempo *t,uint32_t q,uint32_t id,struct slc_io io,uint32_t *g){
 return slc_start_grouped(p,a,b,0,0,0,0,t,q,id,io,g);
}
int slc_step(struct slc_player *p,uint32_t g,unsigned budget,int paused){
 struct srwf_source_tempo_result tr;unsigned i;int64_t value;
 if(!p||p->magic!=SLC_MAGIC)return SLC_INVALID;
 if(g!=p->generation)return SLC_STALE;
 if(!p->running||paused)return SLC_OK;
 if(!budget||budget>100000)return SLC_INVALID;
 for(i=0;i<SLC_GATES;i++)if(p->gates[i].active){
  value=(int64_t)p->gates[i].remaining_q8-p->tempo.increment_q8;
  if(value<=0){
   unsigned j,layer;
   /* Original off queue identifies owner/channel/key, not a unique source-note
    * token. Select only this clock's held IDs; backend still proves ownership.
    * Other matching timers remain alive until their own deadlines. */
   for(j=0;j<SLC_GATES;j++)if(p->gates[j].active&&!p->gates[j].released&&
      (p->grouped?(p->gates[j].channel==p->gates[i].channel&&p->gates[j].key==p->gates[i].key):j==i)){
    p->gates[j].released=1;
    for(layer=0;layer<p->gates[j].layers;layer++)p->io.off(p->io.context,g,p->gates[j].id+layer);
   }
   p->gates[i].active=0;
  }
  else p->gates[i].remaining_q8=(int32_t)value;
 }
 if(p->ended){
  for(i=0;i<SLC_GATES;i++)if(p->gates[i].active)break;
  if(i==SLC_GATES){p->running=0;return SLC_OK;}
 }
 if(srwf_source_tempo_step(&p->tempo,&tr))return fail(p,SLC_INVALID);
 if(p->ended)return SLC_OK;
 value=(int64_t)p->remaining_q8-tr.note_path_increment_q8;
 if(value<INT32_MIN)return fail(p,SLC_OVERFLOW);
 p->remaining_q8=(int32_t)value;
 while(p->remaining_q8<=0){
  if(!budget--)return fail(p,SLC_BUDGET);
  if(p->boundary){
   if(p->first.loop_start==UINT32_MAX){
    p->ended=1;
    for(i=0;i<SLC_GATES;i++)if(p->gates[i].active)break;
    if(i==SLC_GATES)p->running=0;
    return SLC_OK;
   }
   if(p->loops==UINT32_MAX)return fail(p,SLC_OVERFLOW);
   p->loops++;p->in_steady=1;p->wire_ready=0;p->silent_index=0;p->last_tick=p->steady.loop_start;sfl_begin(&p->cursor);
   if(!load(p))return fail(p,SLC_INVALID);
   continue;
  }
  if(p->next.kind==SFL_NOTE||p->next_silent){
   const uint8_t *sizes=p->in_steady?p->steady_groups:p->first_groups;
   unsigned size=p->next_silent?1:(sizes?sizes[p->cursor.index-1]:1);
   if(p->pending_layers){
    if(size||!p->pending_gate)return fail(p,SLC_INVALID);
    i=p->pending_gate-1;
   }else{
    if(!size||size>32)return fail(p,SLC_INVALID);
    for(i=0;i<SLC_GATES;i++)if(!p->gates[i].active)break;
    if(i==SLC_GATES)return fail(p,SLC_CAPACITY);
   }
   if(!p->next_silent&&p->id==UINT32_MAX)return fail(p,SLC_OVERFLOW);
   value=(int64_t)p->next.duration*256+p->remaining_q8;
   if(value<INT32_MIN||value>INT32_MAX)return fail(p,SLC_OVERFLOW);
   if(!p->next_silent){p->id++;if(p->io.on(p->io.context,g,p->id,&p->next)<0)return fail(p,SLC_CALLBACK);}
   if(p->pending_layers){
    p->gates[i].layers++;p->pending_layers--;if(!p->pending_layers)p->pending_gate=0;
   }else{
    p->gates[i].id=p->id;p->gates[i].remaining_q8=(int32_t)value;p->gates[i].active=1;p->gates[i].layers=(uint8_t)(p->next_silent?0:1);p->gates[i].channel=p->next.channel;p->gates[i].key=p->next.key;p->gates[i].released=0;
    p->pending_layers=(uint8_t)(size-1);p->pending_gate=p->pending_layers?(uint8_t)(i+1):0;
   }
  }else if(p->io.control(p->io.context,g,&p->next))return fail(p,SLC_CALLBACK);
  p->last_tick=p->next.tick;
  if(!load(p))return fail(p,SLC_INVALID);
 }
 return SLC_OK;
}
