#include "resident_bank_internal.h"
#include "layer_profile_v2.h"
#include <stddef.h>
#include <stdint.h>
struct sr_resident_ticket {
 const struct lp_player *owner;const struct sr_bank *bank;const struct sr_song *songs;
 const struct sr_resident_entry *entries;
 uint32_t count,generation,policy,range_count;uint8_t build_id[32];
 struct sr_resident_range ranges[SR_RESIDENT_MAX_RANGES];
 struct sr_resident_entry links[SR_RESIDENT_MAX_SONGS];
 struct sr_song song[SR_RESIDENT_MAX_SONGS];struct lp_assets assets[SR_RESIDENT_MAX_SONGS];
 struct slp_profile profiles[SR_RESIDENT_MAX_SONGS];
 struct srwf_source_tempo tempos[SR_RESIDENT_MAX_SONGS];
 struct srp_tables tables[SR_RESIDENT_MAX_SONGS];
};
static struct sr_resident_ticket storage;
static const struct sr_resident_ticket *published;
static uint8_t boot_busy;
static void copy(void*p,const void*q,unsigned n){volatile uint8_t*d=p;const volatile uint8_t*s=q;while(n--)*d++=*s++;}
static int raw_span(const void*p,uint32_t bytes,uintptr_t*end){uintptr_t start=(uintptr_t)p;if(!p||!bytes||bytes>UINTPTR_MAX-start)return 0;*end=start+bytes;return 1;}
static int overlap(const void*a,uint32_t an,const void*b,uint32_t bn){uintptr_t ae,be;if(!raw_span(a,an,&ae)||!raw_span(b,bn,&be))return 1;return (uintptr_t)a<be&&(uintptr_t)b<ae;}
static int span(const struct sr_resident_ticket*t,const void*p,uint32_t count,uint32_t size,unsigned align){
 uint32_t n,i;uintptr_t end;
 if(!count){
  /* Zero-byte span checks do not read memory or invent NULL requirements.
   * Semantic validators below retain their own stricter empty-vector rules. */
  if(!p)return 1;if((uintptr_t)p%align)return 0;
  for(i=0;i<t->range_count;i++){uintptr_t re;if(raw_span(t->ranges[i].base,t->ranges[i].bytes,&re)&&(uintptr_t)p>=(uintptr_t)t->ranges[i].base&&(uintptr_t)p<=re)return 1;}
  return 0;
 }
 if(!size||count>UINT32_MAX/size||(uintptr_t)p%align)return 0;n=count*size;
 if(!raw_span(p,n,&end))return 0;
 for(i=0;i<t->range_count;i++){uintptr_t re;if(raw_span(t->ranges[i].base,t->ranges[i].bytes,&re)&&(uintptr_t)p>=(uintptr_t)t->ranges[i].base&&end<=re)return 1;}
 return 0;
}
#define OBJECT(t,p,type) span(t,p,1,sizeof(type),_Alignof(type))
#define ARRAY(t,p,n,type) span(t,p,n,sizeof(type),_Alignof(type))
static int song_equal(const struct sr_song*a,const struct sr_song*b){return a->route_id==b->route_id&&a->kind==b->kind&&a->programs==b->programs&&a->samples==b->samples&&a->score==b->score&&a->score_size==b->score_size&&a->profile==b->profile&&a->regions==b->regions&&a->region_count==b->region_count;}
static int asset_equal(const struct lp_assets*a,const struct lp_assets*b){return a->song==b->song&&a->steady==b->steady&&a->steady_size==b->steady_size&&a->first_groups==b->first_groups&&a->steady_groups==b->steady_groups&&a->first_count==b->first_count&&a->steady_count==b->steady_count&&a->first_silent==b->first_silent&&a->steady_silent==b->steady_silent&&a->first_silent_count==b->first_silent_count&&a->steady_silent_count==b->steady_silent_count&&a->tempo==b->tempo&&a->mapping==b->mapping&&a->mapping_count==b->mapping_count&&a->initial_note_q8==b->initial_note_q8;}
static int profile_equal(const struct slp_profile*a,const struct slp_profile*b){return a->regions==b->regions&&a->keys==b->keys&&a->bends==b->bends&&a->velocity==b->velocity&&a->program_ranges==b->program_ranges&&a->region_count==b->region_count&&a->key_count==b->key_count&&a->bend_count==b->bend_count&&a->velocity_count==b->velocity_count&&a->program_count==b->program_count;}
static int tempo_equal(const struct srwf_source_tempo*a,const struct srwf_source_tempo*b){return a->segments==b->segments&&a->count==b->count&&a->ppqn==b->ppqn&&a->loop_index==b->loop_index&&a->current_index==b->current_index&&a->remaining_q8==b->remaining_q8&&a->increment_q8==b->increment_q8;}
static int tables_equal(const struct srp_tables*a,const struct srp_tables*b){return a->packed_octave==b->packed_octave&&a->fns==b->fns&&a->packed_count==b->packed_count&&a->fns_count==b->fns_count;}
static int link_equal(const struct sr_resident_entry*a,const struct sr_resident_entry*b){return a->song==b->song&&a->assets==b->assets&&a->source_metadata==b->source_metadata&&a->source_tables==b->source_tables;}
static int ranges_for_entry(const struct sr_resident_ticket*t,const struct sr_resident_entry*e){
 const struct sr_song*s=e->song;const struct lp_assets*a=e->assets;const struct slp_profile*p;
 if(!OBJECT(t,s,struct sr_song)||!span(t,s->score,s->score_size,1,1))return 0;
 if(s->kind==SR_LEGACY_V1)return !a&&!e->source_metadata&&!e->source_tables;
 if(s->kind!=SR_LAYER_V2||!OBJECT(t,s->profile,struct slp_profile)||!OBJECT(t,a,struct lp_assets))return 0;
 p=s->profile;
 if(!s->region_count||s->region_count>65536||!p->region_count||p->region_count>65536||!p->key_count||p->key_count>100000||!p->bend_count||p->bend_count>1792||!p->velocity_count||p->velocity_count>256||!p->program_count||p->program_count>128)return 0;
 if(!ARRAY(t,s->regions,s->region_count,struct sfl_region)||!ARRAY(t,p->regions,p->region_count,struct slp_region)||!ARRAY(t,p->keys,p->key_count,struct slp_keyfit)||!ARRAY(t,p->bends,p->bend_count,struct slp_bend)||!span(t,p->velocity,p->velocity_count,128,1)||!span(t,p->program_ranges,p->program_count,1,1))return 0;
 if(a->song!=s||a->mapping_count!=s->region_count||!ARRAY(t,a->mapping,a->mapping_count,struct sln_region)||!OBJECT(t,a->tempo,struct srwf_source_tempo)||!a->tempo->count||!ARRAY(t,a->tempo->segments,a->tempo->count,struct srwf_source_tempo_segment))return 0;
 if(!span(t,a->steady,a->steady_size,1,1)||!span(t,a->first_groups,a->first_count,1,1)||!span(t,a->steady_groups,a->steady_count,1,1)||!ARRAY(t,a->first_silent,a->first_silent_count,struct slc_silent)||!ARRAY(t,a->steady_silent,a->steady_silent_count,struct slc_silent))return 0;
 if(t->policy==SR_RESIDENT_LEGACY_PROFILE)return !e->source_metadata&&!e->source_tables;
 if(!ARRAY(t,e->source_metadata,s->region_count,struct slm_region)||!OBJECT(t,e->source_tables,struct srp_tables))return 0;
 return e->source_tables->packed_count==192&&e->source_tables->fns_count==1536&&span(t,e->source_tables->packed_octave,192,1,1)&&span(t,e->source_tables->fns,1536,1,1);
}
static int no_on(void*p,uint32_t g,uint32_t id,const struct sfl_event*e){(void)p;(void)g;(void)id;(void)e;return -1;}
static void no_off(void*p,uint32_t g,uint32_t id){(void)p;(void)g;(void)id;}
static int no_control(void*p,uint32_t g,const struct sfl_event*e){(void)p;(void)g;(void)e;return -1;}
static void no_cancel(void*p,uint32_t g){(void)p;(void)g;}
static int validate_one(struct lp_workspace*w,const struct sr_resident_ticket*t,const struct sr_resident_entry*e){
 const struct sr_song*s=e->song;const struct lp_assets*a=e->assets;struct sfsc_stream old;uint32_t i,g;unsigned ch;
 struct srwf_source_tempo tempo;struct slc_io io={0,no_on,no_off,no_control,no_cancel};
 if(!ranges_for_entry(t,e)||!s->programs||s->programs>128||!s->samples||s->samples>256||s->score_size<28)return SR_INVALID;
 if(s->kind==SR_LEGACY_V1)return s->route_id==31&&s->programs==12&&s->samples==21&&!s->profile&&!s->regions&&!s->region_count&&!sfsc_open(&old,s->score,s->score_size,12,21)&&old.ppqn==44100?0:SR_INVALID;
 if(s->profile->program_count!=s->programs||s->profile->region_count!=s->region_count)return SR_INVALID;
 if((t->policy==SR_RESIDENT_LEGACY_PROFILE?slp_init(&w->profile,s->profile):slp2_init(&w->profile,s->profile))||sfl_open(&w->first,s->score,s->score_size,s->programs,s->samples,s->regions,s->region_count))return SR_INVALID;
 for(i=0;i<s->region_count;i++){
  const struct slp_region*p=s->profile->regions+i;const struct sln_region*m=a->mapping+i;
  if(s->regions[i].program!=p->program||s->regions[i].sample!=p->sample||m->source_program!=p->program||m->sample!=p->sample||m->key_low!=p->low||m->key_high!=p->high)return SR_INVALID;
  for(ch=0;ch<16;ch++)if(m->native_program[ch]<-1||m->native_program[ch]>127)return SR_INVALID;
  if(t->policy==SR_RESIDENT_SOURCE_PROFILE_V2&&slm_validate(e->source_metadata+i,p))return SR_INVALID;
 }
 if(a->steady&&sfl_open(&w->steady,a->steady,a->steady_size,s->programs,s->samples,s->regions,s->region_count))return SR_INVALID;
 if(!a->steady&&(a->steady_size||a->steady_count||a->steady_silent_count))return SR_INVALID;
 if(srwf_source_tempo_init(&tempo,a->tempo->segments,a->tempo->count,a->tempo->ppqn,a->tempo->loop_index,a->tempo->current_index,a->tempo->remaining_q8)||!tempo_equal(&tempo,a->tempo))return SR_INVALID;
 slc_init(&w->next);
 return slc_start_source(&w->next,&w->first,a->steady?&w->steady:0,a->first_groups,a->first_count,a->steady_groups,a->steady_count,a->first_silent,a->first_silent_count,a->steady_silent,a->steady_silent_count,a->tempo,a->initial_note_q8,0,io,&g)?SR_INVALID:0;
}
static int identity(const struct sr_resident_ticket*t,const struct lp_player*p,const struct sr_bank*b,uint32_t g,uint32_t policy){
 uint32_t i;
 if(!t||t!=published||published!=&storage||p!=t->owner||b!=t->bank||g!=t->generation||policy!=t->policy)return 0;
 if(b->songs!=t->songs||b->count!=t->count)return 0;
 for(i=0;i<t->count;i++){
  const struct sr_resident_entry*e=t->links+i;
  if(!link_equal(t->entries+i,e)||!song_equal(t->songs+i,t->song+i))return 0;
  if(e->assets&&(!asset_equal(e->assets,t->assets+i)||!profile_equal(e->song->profile,t->profiles+i)||!tempo_equal(e->assets->tempo,t->tempos+i)))return 0;
  if(e->source_tables&&!tables_equal(e->source_tables,t->tables+i))return 0;
 }
 return 1;
}
int sr_resident_boot_validate(struct lp_workspace*w,struct lp_player*p,const struct sr_bank*b,const struct sr_resident_entry*entries,const struct sr_resident_range*r,uint32_t count,uint32_t g,uint32_t policy,const uint8_t build[32],const struct sr_resident_ticket**out){
 uint32_t i,j;unsigned any=0;int result=SR_INVALID;
 if(!w||!p||!b||!entries||!r||!out||!build||!g||!count||count>SR_RESIDENT_MAX_RANGES||(policy!=SR_RESIDENT_LEGACY_PROFILE&&policy!=SR_RESIDENT_SOURCE_PROFILE_V2))return SR_INVALID;
 if(overlap(w,sizeof *w,p,sizeof *p))return SR_INVALID;
 if(published||boot_busy||w->busy||p->selected.pinned||p->selected.generation||p->selected.bank||p->selected.song||p->active||p->fault||p->assets||p->native||!p->ops.close)return SR_BUSY;
 for(i=0;i<32;i++)any|=build[i];if(!any)return SR_INVALID;
 for(i=0;i<count;i++){
  uintptr_t end;if(!raw_span(r[i].base,r[i].bytes,&end)||overlap(r[i].base,r[i].bytes,p,sizeof *p)||overlap(r[i].base,r[i].bytes,w,sizeof *w)||overlap(r[i].base,r[i].bytes,&storage,sizeof storage))return SR_INVALID;
  for(j=0;j<i;j++)if(overlap(r[i].base,r[i].bytes,r[j].base,r[j].bytes))return SR_INVALID;
 }
 boot_busy=1;w->busy=1;storage.range_count=count;storage.policy=policy;
 copy(storage.ranges,r,count*sizeof *r);
 if(!OBJECT(&storage,b,struct sr_bank)||!b->count||b->count>SR_RESIDENT_MAX_SONGS||!ARRAY(&storage,b->songs,b->count,struct sr_song)||!ARRAY(&storage,entries,b->count,struct sr_resident_entry))goto done;
 for(i=0;i<b->count;i++){
  if(entries[i].song!=b->songs+i||!ranges_for_entry(&storage,entries+i))goto done;
  for(j=0;j<i;j++)if(b->songs[i].route_id==b->songs[j].route_id)goto done;
 }
 /* Preserve old bank validator semantics for legacy-profile policy exactly. */
 if(policy==SR_RESIDENT_LEGACY_PROFILE&&sr_validate(b))goto done;
 for(i=0;i<b->count;i++)if(validate_one(w,&storage,entries+i))goto done;
 storage.owner=p;storage.bank=b;storage.songs=b->songs;storage.entries=entries;storage.count=b->count;storage.generation=g;copy(storage.build_id,build,32);
 for(i=0;i<b->count;i++){
  const struct sr_resident_entry*e=entries+i;copy(storage.links+i,e,sizeof *e);copy(storage.song+i,e->song,sizeof *e->song);
  if(e->assets){copy(storage.assets+i,e->assets,sizeof *e->assets);copy(storage.profiles+i,e->song->profile,sizeof *e->song->profile);copy(storage.tempos+i,e->assets->tempo,sizeof *e->assets->tempo);}
  if(e->source_tables)copy(storage.tables+i,e->source_tables,sizeof *e->source_tables);
 }
 published=&storage;*out=published;result=0;
 done:w->busy=0;boot_busy=0;return result;
}
int sr_resident_validate_selected_locked(struct lp_workspace*w,const struct sr_resident_ticket*t,const struct lp_player*p,const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,uint32_t g,uint32_t policy,struct sr_resident_entry*out){
 uint32_t i;if(!w||!p||overlap(w,sizeof *w,p,sizeof *p)||w->busy!=1||!out||!identity(t,p,b,g,policy))return SR_INVALID;
 for(i=0;i<t->count;i++)if(s==t->songs+i){if(a!=t->links[i].assets||validate_one(w,t,t->links+i))return SR_INVALID;copy(out,t->links+i,sizeof *out);return 0;}
 return SR_INVALID;
}
int sr_resident_validate_selected(struct lp_workspace*w,const struct sr_resident_ticket*t,const struct lp_player*p,const struct sr_bank*b,const struct sr_song*s,const struct lp_assets*a,uint32_t g,uint32_t policy,struct sr_resident_entry*out){
 int result;if(!w||!p||overlap(w,sizeof *w,p,sizeof *p))return SR_INVALID;if(w->busy)return SR_BUSY;w->busy=1;result=sr_resident_validate_selected_locked(w,t,p,b,s,a,g,policy,out);w->busy=0;return result;
}
int sr_resident_resolve(const struct sr_resident_ticket*t,const struct lp_player*p,const struct sr_bank*b,uint32_t g,uint32_t policy,const uint8_t*q,uint32_t n,struct sr_resident_entry*out){
 struct sr_bank canonical;const struct sr_song*selected=0;uint32_t i;int result;
 if(!out||!identity(t,p,b,g,policy))return SR_INVALID;canonical.songs=t->song;canonical.count=t->count;
 result=sr_resolve(&canonical,q,n,&selected);if(result!=SR_SELECTED)return result;
 for(i=0;i<t->count;i++)if(selected==t->song+i){copy(out,t->links+i,sizeof *out);return SR_SELECTED;}
 return SR_INVALID;
}
