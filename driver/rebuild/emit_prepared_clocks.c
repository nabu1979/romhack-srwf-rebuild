/* Build host only. Emits PRIVATE C initial states from validated song data. */
#include <assert.h>
#include <stdio.h>
#include "layer_player.h"
#include "resident_bank.h"
#include "layer_profile_v2.h"
#include "source_metadata.h"
extern const struct sr_bank technical_bank;
extern const struct sr_resident_entry catalog_entries[];
static int on(void*x,uint32_t g,uint32_t id,const struct sfl_event*e){(void)x;(void)g;(void)id;(void)e;assert(0);return -1;}
static void off(void*x,uint32_t g,uint32_t id){(void)x;(void)g;(void)id;assert(0);}
static int control(void*x,uint32_t g,const struct sfl_event*e){(void)x;(void)g;(void)e;assert(0);return -1;}
static void cancel(void*x,uint32_t g){(void)x;(void)g;assert(0);}
static void stream(const char*field,const char*phase,unsigned record,const struct sfl_stream*s){
 printf(".%s={.data=r%u_%s,.regions=r%u_regions,.size=%u,.ppqn=%u,.loop_start=%uu,.end_tick=%u,.count=%u,.region_count=%u,.programs=%u,.samples=%u},\n",field,record,phase,record,s->size,s->ppqn,s->loop_start,s->end_tick,s->count,s->region_count,s->programs,s->samples);
}
static void event(const char*field,const struct sfl_event*e){
 printf(".%s={.tick=%u,.duration=%u,.tempo=%u,.pitch=%u,.region=%u,.kind=%u,.channel=%u,.key=%u,.velocity=%u,.program=%u,.sample=%u,.controller=%u,.value=%u},\n",field,e->tick,e->duration,e->tempo,e->pitch,e->region,e->kind,e->channel,e->key,e->velocity,e->program,e->sample,e->controller,e->value);
}
int main(void){unsigned j;
 puts("/* Private generated state; do not commit game-derived data. */\n#include \"srwf_layer_clock.h\"");
 for(j=0;j<technical_bank.count;j++){
  const struct sr_song*s=technical_bank.songs+j;const struct lp_assets*a=catalog_entries[j].assets;unsigned r=s->route_id;
  printf("extern const uint8_t r%u_first[],r%u_first_groups[];\nextern const struct sfl_region r%u_regions[];\nextern const struct srwf_source_tempo_segment r%u_segments[];\n",r,r,r,r);
  if(a->steady)printf("extern const uint8_t r%u_steady[],r%u_steady_groups[];\n",r,r);
  if(a->first_silent_count)printf("extern const struct slc_silent r%u_first_silent[];\n",r);
  if(a->steady_silent_count)printf("extern const struct slc_silent r%u_steady_silent[];\n",r);
 }
 printf("const uint32_t sr_boot_clock_count=%u;\nconst struct slc_player sr_boot_clocks[]={\n",technical_bank.count);
 for(j=0;j<technical_bank.count;j++){
  const struct sr_song*s=technical_bank.songs+j;const struct lp_assets*a=catalog_entries[j].assets;struct sfl_stream first,steady;struct slc_player c;uint32_t g;unsigned r=s->route_id,i;struct slc_io io={0,on,off,control,cancel};
  {struct slp_state profile;unsigned region,ch;
   assert(s->profile->program_count==s->programs&&s->profile->region_count==s->region_count);
   assert(!slp2_init(&profile,s->profile));
   for(region=0;region<s->region_count;region++){
    const struct slp_region*p=s->profile->regions+region;const struct sln_region*m=a->mapping+region;
    assert(s->regions[region].program==p->program&&s->regions[region].sample==p->sample);
    assert(m->source_program==p->program&&m->sample==p->sample&&m->key_low==p->low&&m->key_high==p->high);
    for(ch=0;ch<16;ch++)assert(m->native_program[ch]>=-1&&m->native_program[ch]<=127);
    assert(!slm_validate(catalog_entries[j].source_metadata+region,p));
   }
  }
  assert(!sfl_open(&first,s->score,s->score_size,s->programs,s->samples,s->regions,s->region_count));
  if(a->steady)assert(!sfl_open(&steady,a->steady,a->steady_size,s->programs,s->samples,s->regions,s->region_count));
  slc_init(&c);assert(!slc_start_source(&c,&first,a->steady?&steady:0,a->first_groups,a->first_count,a->steady_groups,a->steady_count,a->first_silent,a->first_silent_count,a->steady_silent,a->steady_silent_count,a->tempo,a->initial_note_q8,0,io,&g));
  for(i=0;i<SLC_GATES;i++)assert(!c.gates[i].active);
  puts("{");stream("first","first",r,&c.first);if(a->steady)stream("steady","steady",r,&c.steady);
  printf(".cursor={.offset=%u,.index=%u,.tick=%u},\n",c.cursor.offset,c.cursor.index,c.cursor.tick);
  event("next",&c.next);event("wire_next",&c.wire_next);
  printf(".tempo={.segments=r%u_segments,.count=%u,.ppqn=%u,.loop_index=%u,.current_index=%u,.remaining_q8=%uu,.increment_q8=%u},\n",r,c.tempo.count,c.tempo.ppqn,c.tempo.loop_index,c.tempo.current_index,c.tempo.remaining_q8,c.tempo.increment_q8);
  printf(".first_groups=r%u_first_groups,",r);if(a->steady)printf(".steady_groups=r%u_steady_groups,",r);
  if(a->first_silent_count)printf(".first_silent=r%u_first_silent,",r);
  if(a->steady_silent_count)printf(".steady_silent=r%u_steady_silent,",r);
  puts("");
#define FIELD(x) printf("." #x "=%uu,",(unsigned)c.x)
  FIELD(first_silent_count);FIELD(steady_silent_count);FIELD(silent_index);FIELD(magic);FIELD(generation);FIELD(id);FIELD(loops);FIELD(last_tick);
  printf(".remaining_q8=%d,",c.remaining_q8);
  FIELD(running);FIELD(in_steady);FIELD(boundary);FIELD(ended);FIELD(retired);FIELD(pending_gate);FIELD(pending_layers);FIELD(grouped);FIELD(wire_ready);FIELD(next_silent);
#undef FIELD
  puts("},");
 }
 puts("};");return 0;
}
