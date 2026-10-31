#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "layer_player.h"
#include "resident_bank.h"
#include "source_batch.h"
#include "prepared_clock.h"
extern const struct sr_bank technical_bank;
#ifdef SRB_COMPILED_TEMPLATES
extern const struct slc_player sr_boot_clocks[];
#endif
extern const struct sr_resident_entry catalog_entries[];
struct trace {uint64_t hash;uint32_t on,off,control,cancel;};
static void add(struct trace*t,uint32_t x){t->hash=(t->hash^x)*UINT64_C(1099511628211);}
static int on(void*x,uint32_t g,uint32_t id,const struct sfl_event*e){struct trace*t=x;++t->on;add(t,1);add(t,g);add(t,id);add(t,e->tick);add(t,e->duration);add(t,e->region);add(t,e->channel);add(t,e->key);add(t,e->velocity);return 0;}
static void off(void*x,uint32_t g,uint32_t id){struct trace*t=x;++t->off;add(t,2);add(t,g);add(t,id);}
static int control(void*x,uint32_t g,const struct sfl_event*e){struct trace*t=x;++t->control;add(t,3);add(t,g);add(t,e->kind);add(t,e->channel);add(t,e->controller);add(t,e->value);add(t,e->program);return 0;}
static void cancel(void*x,uint32_t g){struct trace*t=x;++t->cancel;add(t,4);add(t,g);}
/* Normalize only C padding and callback context; compare every state field. */
static void normalize(struct slc_player*d,const struct slc_player*s){unsigned i;memset(d,0,sizeof *d);
#define CPY(x) memcpy(&d->x,&s->x,sizeof d->x)
 CPY(first.data);
 CPY(first.regions);
 CPY(first.size);
 CPY(first.ppqn);
 CPY(first.loop_start);
 CPY(first.end_tick);
 CPY(first.count);
 CPY(first.region_count);
 CPY(first.programs);
 CPY(first.samples);
 CPY(steady.data);
 CPY(steady.regions);
 CPY(steady.size);
 CPY(steady.ppqn);
 CPY(steady.loop_start);
 CPY(steady.end_tick);
 CPY(steady.count);
 CPY(steady.region_count);
 CPY(steady.programs);
 CPY(steady.samples);
 CPY(cursor.offset);
 CPY(cursor.index);
 CPY(cursor.tick);
 CPY(next.tick);
 CPY(next.duration);
 CPY(next.tempo);
 CPY(next.pitch);
 CPY(next.region);
 CPY(next.kind);
 CPY(next.channel);
 CPY(next.key);
 CPY(next.velocity);
 CPY(next.program);
 CPY(next.sample);
 CPY(next.controller);
 CPY(next.value);
 CPY(wire_next.tick);
 CPY(wire_next.duration);
 CPY(wire_next.tempo);
 CPY(wire_next.pitch);
 CPY(wire_next.region);
 CPY(wire_next.kind);
 CPY(wire_next.channel);
 CPY(wire_next.key);
 CPY(wire_next.velocity);
 CPY(wire_next.program);
 CPY(wire_next.sample);
 CPY(wire_next.controller);
 CPY(wire_next.value);
 CPY(tempo.segments);
 CPY(tempo.count);
 CPY(tempo.ppqn);
 CPY(tempo.loop_index);
 CPY(tempo.current_index);
 CPY(tempo.remaining_q8);
 CPY(tempo.increment_q8);
 CPY(io.on);
 CPY(io.off);
 CPY(io.control);
 CPY(io.cancel);
 CPY(first_groups);
 CPY(steady_groups);
 CPY(first_silent);
 CPY(steady_silent);
 CPY(first_silent_count);
 CPY(steady_silent_count);
 CPY(silent_index);
 CPY(magic);
 CPY(generation);
 CPY(id);
 CPY(loops);
 CPY(last_tick);
 CPY(remaining_q8);
 CPY(running);
 CPY(in_steady);
 CPY(boundary);
 CPY(ended);
 CPY(retired);
 CPY(pending_gate);
 CPY(pending_layers);
 CPY(grouped);
 CPY(wire_ready);
 CPY(next_silent);
 for(i=0;i<SLC_GATES;i++){CPY(gates[i].id);CPY(gates[i].remaining_q8);CPY(gates[i].active);CPY(gates[i].layers);CPY(gates[i].channel);CPY(gates[i].key);CPY(gates[i].released);}
#undef CPY
}
static int same(const struct slc_player*a,const struct slc_player*b){struct slc_player x,y;normalize(&x,a);normalize(&y,b);return !memcmp(&x,&y,sizeof x);}
int main(void){unsigned j;
 for(j=0;j<technical_bank.count;j++){
  const struct sr_song*s=technical_bank.songs+j;const struct lp_assets*a=catalog_entries[j].assets;
  struct slc_player old,fast,cmp;struct sfl_stream first,steady;struct trace t[2]={{0},{0}};
  struct slc_io io={t,on,off,control,cancel};struct srb_work w={0};uint32_t g,fraction=0;unsigned frame=0,total=0;
  assert(!sfl_open(&first,s->score,s->score_size,s->programs,s->samples,s->regions,s->region_count));
  if(a->steady)assert(!sfl_open(&steady,a->steady,a->steady_size,s->programs,s->samples,s->regions,s->region_count));
  slc_init(&old);
  assert(!slc_start_source(&old,&first,a->steady?&steady:0,a->first_groups,a->first_count,a->steady_groups,a->steady_count,a->first_silent,a->first_silent_count,a->steady_silent,a->steady_silent_count,a->tempo,a->initial_note_q8,0,io,&g));
  {
   struct srb_score score={&first,a->steady?&steady:0,a->first_groups,a->steady_groups,a->first_count,a->steady_count,a->first_silent,a->steady_silent,a->first_silent_count,a->steady_silent_count,a->tempo,a->initial_note_q8};
   struct srb_prepared prepared;uint32_t fast_generation;
   assert(!srb_prepare(&prepared,&score));slc_init(&fast);io.context=&t[1];
   assert(!srb_start_prepared(&fast,&prepared,0,io,&fast_generation));assert(g==fast_generation);
#ifdef SRB_COMPILED_TEMPLATES
   fast=sr_boot_clocks[j];fast.io=io;
#endif
   cmp=fast;cmp.io.context=old.io.context;assert(same(&cmp,&old));
   /* Starting over a live clock is rejected without changing it. */
   cmp=fast;assert(srb_start_prepared(&fast,&prepared,0,io,&fast_generation)==SLC_INVALID);
   assert(!memcmp(&cmp,&fast,sizeof fast));
  }
  /* Two actual loop boundaries, or drain a one-shot; bounded to ten minutes. */
  do{
   unsigned i,steps;int r=0,r2;fraction+=44100;steps=fraction/(88*60);fraction%=88*60;
   for(i=0;i<steps;i++){r=slc_step(&old,g,64,0);if(r)break;}
   r2=srb_advance(&fast,g,steps,64,0,&w);assert(r==r2);assert(!r);
   assert(!memcmp(&t[0],&t[1],sizeof t[0]));cmp=fast;cmp.io.context=old.io.context;
   if(!same(&cmp,&old)){fprintf(stderr,"state mismatch record %u frame %u\n",s->route_id,frame);return 1;}
   total+=steps;++frame;
  }while(old.running&&old.loops<2&&frame<36000);
  assert(!old.running||old.loops>=2);
  cmp=fast;assert(!srb_advance(&fast,g,9,64,1,0));assert(!memcmp(&cmp,&fast,sizeof fast));
  assert(srb_advance(&fast,g+1,9,64,0,0)==SLC_STALE);assert(!memcmp(&cmp,&fast,sizeof fast));
  printf("record=%u frames=%u source_steps=%u skipped=%u full=%u on=%u off=%u loops=%u\n",s->route_id,frame,total,w.skipped_steps,w.full_steps,t[0].on,t[0].off,old.loops);
 }
 return 0;
}
