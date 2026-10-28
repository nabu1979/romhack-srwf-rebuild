#include "srwf_stream_player.h"
void sfp_init(struct sfp_player *p){
 unsigned i;volatile uint8_t *b=(volatile uint8_t *)p;if(p)for(i=0;i<sizeof(*p);i++)b[i]=0;
}
static void release(struct sfp_player *p){
 unsigned i;for(i=0;i<24;i++)if(p->active&(1u<<i))p->io.off(p->io.context,p->generation,p->gates[i].id);
 p->active=0;p->io.cancel(p->io.context,p->generation);p->running=0;p->budget=0;
}
static int fail(struct sfp_player *p,int e){release(p);return e;}
int sfp_stop(struct sfp_player *p,uint32_t g){if(!p||p->generation!=g)return SFP_STALE;if(p->running)release(p);return SFP_OK;}
static int peek(struct sfp_player *p){
 int r;p->after=p->cursor;r=sfsc_next(&p->stream,&p->after,&p->next);
 if(r==SFSC_ERROR)return 0;
 p->has_next=(uint8_t)(r==SFSC_EVENT);return 1;
}
int sfp_start(struct sfp_player *p,const struct sfsc_stream *s,uint32_t tempo,struct sfp_io io,uint32_t *g){
 struct sfsc_stream v;struct sfsc_cursor c,loop,before;struct sfsc_event e;int r,found=0;
 if(!p||!s||!g||!tempo||!io.on||!io.off||!io.control||!io.cancel||p->generation==UINT32_MAX)return SFP_INVALID;
 if(sfsc_open(&v,s->data,s->size,s->programs,s->samples)!=0)return SFP_INVALID;
 sfsc_begin(&c);loop=c;
 while((before=c,(r=sfsc_next(&v,&c,&e)))==SFSC_EVENT){
  if(!found&&v.loop_start!=UINT32_MAX&&e.tick>=v.loop_start){loop=before;found=1;}
 }
 if(r!=SFSC_END||(v.loop_start!=UINT32_MAX&&!found))return SFP_INVALID;
 if(p->running)release(p);
 p->stream=v;p->io=io;p->generation++;p->id=0;p->tick=0;p->epoch=0;p->tempo=tempo;p->loops=0;p->active=0;p->budget=0;p->running=1;p->loop_cursor=loop;sfsc_begin(&p->cursor);
 *g=p->generation;if(!peek(p))return fail(p,SFP_INVALID);return SFP_OK;
}
int sfp_advance(struct sfp_player *p,uint32_t g,uint32_t us,unsigned steps){
 uint64_t added,wait;uint32_t target,event_tick,end;unsigned chosen,i;int action;
 if(!p||p->generation!=g)return SFP_STALE;
 if(!p->running)return SFP_OK;
 added=(uint64_t)us*p->stream.ppqn;if(UINT64_MAX-p->budget<added)return fail(p,SFP_OVERFLOW);p->budget+=added;
 while(p->running){
  if(p->stream.end_tick>UINT32_MAX-p->epoch)return fail(p,SFP_OVERFLOW);
  end=p->epoch+p->stream.end_tick;target=end;action=2;chosen=24;
  if(p->has_next){
   if(p->next.tick>UINT32_MAX-p->epoch)return fail(p,SFP_OVERFLOW);
   event_tick=p->epoch+p->next.tick;if(event_tick<=target){target=event_tick;action=1;}
  }
  for(i=0;i<24;i++)if((p->active&(1u<<i))&&p->gates[i].due<=target){target=p->gates[i].due;action=0;chosen=i;}
  if(target<p->tick)return fail(p,SFP_INVALID);
  wait=(uint64_t)(target-p->tick)*p->tempo;if(p->budget<wait)return SFP_OK;
  if(!steps)return SFP_MORE;
  steps--;p->budget-=wait;p->tick=target;
  if(action==0){p->io.off(p->io.context,g,p->gates[chosen].id);p->active&=~(1u<<chosen);}
  else if(action==1){
   struct sfsc_event *e=&p->next;
   if(e->kind==SFSC_NOTE){
    for(chosen=0;chosen<24;chosen++)if(!(p->active&(1u<<chosen)))break;
    if(chosen==24)return fail(p,SFP_FULL);
    if(p->id==UINT32_MAX||e->duration>UINT32_MAX-p->tick)return fail(p,SFP_OVERFLOW);
    p->id++;
    if(p->io.on(p->io.context,g,p->id,e)!=0)return fail(p,SFP_CALLBACK);
    p->gates[chosen].id=p->id;p->gates[chosen].due=p->tick+e->duration;p->active|=1u<<chosen;
   }else{
    if(p->io.control(p->io.context,g,e)!=0)return fail(p,SFP_CALLBACK);
    if(e->kind==SFSC_TEMPO)p->tempo=e->tempo;
   }
   p->cursor=p->after;if(!peek(p))return fail(p,SFP_INVALID);
  }else{
   uint32_t length;
   if(p->stream.loop_start==UINT32_MAX){release(p);return SFP_OK;}
   length=p->stream.end_tick-p->stream.loop_start;
   if(length>UINT32_MAX-p->epoch||p->loops==UINT32_MAX)return fail(p,SFP_OVERFLOW);
   p->epoch+=length;p->loops++;p->cursor=p->loop_cursor;if(!peek(p))return fail(p,SFP_INVALID);
  }
 }
 return SFP_OK;
}
