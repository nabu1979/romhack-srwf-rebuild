/* Local all-registration differential fixture. Not a hardware/native allocator.
 * Round-robin observed allocation deliberately exercises lease stealing.
 * State is serialized field-by-field: no pointer/struct-padding hashing.
 */
#include <assert.h>
#ifdef NDEBUG
#error This diagnostic requires assertions enabled
#endif
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common_player_v2.h"
extern const struct sr_bank technical_bank;
extern const struct sr_resident_entry catalog_entries[65];
extern const unsigned char __start_srconst[],__stop_srconst[];
static struct lp2_player player; static struct lp2_workspace work;
static struct slr_pool pool; static struct svl_context leases;
static struct svs_adapter shadows; static struct snv_binding native;
static unsigned char records[1296],shadow[384],dirty[24],kon[4],kof[4],context[176];
static uint32_t now,callback_index,cadence_fraction; static unsigned calls,closes,events[6],offs,cancels,value_changes,value_calls;
static uint64_t event_hash,native_hash,value_hash,state_hash;
static struct {uint64_t note;struct svs_values v;unsigned valid;} applied[24];
#define SEED UINT64_C(14695981039346656037)
static void h64(uint64_t*h,uint64_t n){unsigned i;for(i=0;i<8;i++){*h^=(unsigned char)n;*h*=UINT64_C(1099511628211);n>>=8;}}
static void bytes(uint64_t*h,const void*p,unsigned n){const unsigned char*b=p;while(n--){*h^=*b++;*h*=UINT64_C(1099511628211);}}
#define H(HASH,VALUE) h64(&(HASH),(uint64_t)(VALUE))
static void event(uint64_t*h,const struct sfl_event*e){
 h64(h,e->tick);h64(h,e->duration);h64(h,e->tempo);h64(h,e->pitch);h64(h,e->region);
 h64(h,e->kind);h64(h,e->channel);h64(h,e->key);h64(h,e->velocity);h64(h,e->program);h64(h,e->sample);h64(h,e->controller);h64(h,e->value);
}
static void token(uint64_t*h,struct svl_token t){h64(h,t.epoch);h64(h,t.note);h64(h,t.session);h64(h,t.voice);}
static void record_value(unsigned v,uint64_t note,struct svs_values x){
 assert(v<24);value_calls++;
 if(applied[v].valid&&applied[v].note==note&&applied[v].v.left==x.left&&applied[v].v.right==x.right&&applied[v].v.pitch==x.pitch&&applied[v].v.adsr1==x.adsr1&&applied[v].v.adsr2==x.adsr2)return;
 applied[v].valid=1;applied[v].note=note;applied[v].v=x;value_changes++;
 H(value_hash,callback_index);H(value_hash,now);H(value_hash,v);H(value_hash,note);H(value_hash,x.left);H(value_hash,x.right);H(value_hash,x.pitch);H(value_hash,x.adsr1);H(value_hash,x.adsr2);
}
int __real_sov_apply_locked(struct svl_context*,struct svs_adapter*,struct svl_token,struct svs_values);
int __wrap_sov_apply_locked(struct svl_context*l,struct svs_adapter*s,struct svl_token t,struct svs_values x){int r=__real_sov_apply_locked(l,s,t,x);if(!r)record_value(t.voice,t.note,x);return r;}
int __real_srt_apply_locked(struct svl_context*,struct svs_adapter*,struct sov_masks,const struct srt_token*,uint16_t,uint16_t,uint16_t);
int __wrap_srt_apply_locked(struct svl_context*l,struct svs_adapter*s,struct sov_masks m,const struct srt_token*t,uint16_t left,uint16_t right,uint16_t pitch){
 int r=__real_srt_apply_locked(l,s,m,t,left,right,pitch);if(!r){struct svs_values x=applied[t->voice].v;x.left=left;x.right=right;x.pitch=pitch;record_value(t->voice,t->note,x);}return r;
}
static void trace_header(unsigned kind,uint32_t g,uint32_t id){H(event_hash,kind);H(event_hash,g);H(event_hash,id);H(event_hash,now);H(event_hash,callback_index);}
int __real_sln_on(void*,uint32_t,uint32_t,const struct sfl_event*);
void __real_sln_off(void*,uint32_t,uint32_t);
int __real_sln_control(void*,uint32_t,const struct sfl_event*);
void __real_sln_cancel(void*,uint32_t);
int __wrap_sln_on(void*c,uint32_t g,uint32_t id,const struct sfl_event*e){assert(e->kind<6);events[e->kind]++;trace_header(1,g,id);event(&event_hash,e);return __real_sln_on(c,g,id,e);}
void __wrap_sln_off(void*c,uint32_t g,uint32_t id){offs++;trace_header(2,g,id);__real_sln_off(c,g,id);}
int __wrap_sln_control(void*c,uint32_t g,const struct sfl_event*e){assert(e->kind<6);events[e->kind]++;trace_header(3,g,0);event(&event_hash,e);return __real_sln_control(c,g,e);}
void __wrap_sln_cancel(void*c,uint32_t g){cancels++;trace_header(4,g,0);__real_sln_cancel(c,g);}
static void wr(unsigned char*p,unsigned x){p[0]=(unsigned char)x;p[1]=(unsigned char)(x>>8);}
static int enter(void*c){(void)c;return 1;}static void leave(void*c){(void)c;}
static int32_t on(void*c,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 unsigned v=calls++%24;unsigned char*r=records+v*54;(void)c;assert(velocity==127&&pan==64);
 H(native_hash,callback_index);H(native_hash,now);H(native_hash,v);H(native_hash,owner);H(native_hash,vab);H(native_hash,program);H(native_hash,key);H(native_hash,velocity);H(native_hash,pan);
 srwf_native_alloc_observe(v);memset(r,0,54);r[29]=1;wr(r+16,owner);wr(r+24,vab);wr(r+20,program);wr(r+14,key);return (int32_t)(1u<<v);
}
static int no_start(void*c,const struct sr_song*s,uint32_t g){(void)c;(void)s;(void)g;assert(0);return -1;}
static int no_step(void*c,uint32_t g,unsigned b,int p){(void)c;(void)g;(void)b;(void)p;assert(0);return -1;}
static int no_stop(void*c,uint32_t g){(void)c;(void)g;assert(0);return -1;}
static int unbind(void*c,uint32_t g){(void)c;(void)g;return 0;}
static int close_(void*c,const struct sr_song*s,uint32_t g){unsigned i;(void)c;(void)s;(void)g;
 assert(!player.base.layer.bound&&!native.fault&&!player.base.layer.unresolved);
 for(i=0;i<24;i++)assert(!native.valid[i]&&!pool.voices[i].active);closes++;return 0;
}
static uint64_t snapshot(void){
 uint64_t h=SEED;unsigned i;struct lp_player*p=&player.base;struct slc_player*q=&p->clock;
 H(h,p->selected.generation);H(h,p->selected.pinned);H(h,p->active);H(h,p->paused);H(h,p->fault);H(h,p->unbound);H(h,p->stopped);H(h,player.busy);
 H(h,q->cursor.offset);H(h,q->cursor.index);H(h,q->cursor.tick);event(&h,&q->next);event(&h,&q->wire_next);
 H(h,q->tempo.count);H(h,q->tempo.ppqn);H(h,q->tempo.loop_index);H(h,q->tempo.current_index);H(h,q->tempo.remaining_q8);H(h,q->tempo.increment_q8);
 H(h,q->first_silent_count);H(h,q->steady_silent_count);H(h,q->silent_index);H(h,q->magic);H(h,q->generation);H(h,q->id);H(h,q->loops);H(h,q->last_tick);H(h,q->remaining_q8);
 H(h,q->running);H(h,q->in_steady);H(h,q->boundary);H(h,q->ended);H(h,q->retired);H(h,q->pending_gate);H(h,q->pending_layers);H(h,q->grouped);H(h,q->wire_ready);H(h,q->next_silent);
 for(i=0;i<32;i++){struct slc_gate*g=&q->gates[i];H(h,g->id);H(h,g->remaining_q8);H(h,g->active);H(h,g->layers);H(h,g->channel);H(h,g->key);H(h,g->released);}
 H(h,p->profile.master_left);H(h,p->profile.master_right);
 for(i=0;i<16;i++){struct slp_channel*c=&p->profile.channels[i];H(h,c->volume);H(h,c->expression);H(h,c->combined);H(h,c->pan);H(h,c->program);H(h,c->bend_word);}
 H(h,p->strict.failed_id);H(h,p->strict.failed_generation);H(h,p->strict.cancels);H(h,p->strict.failure);H(h,p->strict.remaining_known);H(h,p->strict.cancel_unresolved);H(h,p->strict.cancel_blocked);
 H(h,p->layer.region_count);H(h,p->layer.generation);H(h,p->layer.last_id);H(h,p->layer.phase);H(h,p->layer.dropped);H(h,p->layer.stolen);H(h,p->layer.bound);H(h,p->layer.fault);H(h,p->layer.retain_tails);H(h,p->layer.unresolved);
 H(h,player.bridge.generation);H(h,player.bridge.at_sample);H(h,player.bridge.quality_flags);H(h,player.bridge.fastest_period_samples);
 H(h,pool.initialized);H(h,leases.session);H(h,leases.poisoned);H(h,shadows.generation);H(h,native.owner);H(h,native.vab);H(h,native.session);H(h,native.last_note);H(h,native.fault);
 for(i=0;i<24;i++){
  struct sln_note*n=&p->layer.notes[i];struct sln_tail*t=&p->layer.tails[i];struct slr_voice*v=&pool.voices[i];struct svs_lease*s=&shadows.leases[i];struct svl_slot*l=&leases.slots[i];
  H(h,n->id);event(&h,&n->event);H(h,n->live);H(h,n->wheel_gate);
  H(h,t->token.epoch);H(h,t->token.session);H(h,t->token.note);H(h,t->token.voice);H(h,t->token.valid);bytes(&h,t->token.record,54);event(&h,&t->event);H(h,t->wheel_gate);
  H(h,v->oscillator.counter);H(h,v->oscillator.timer);H(h,v->config.frequency);H(h,v->config.pitch_wave);H(h,v->config.pitch_depth);H(h,v->config.amp_wave);H(h,v->config.amp_depth);H(h,v->config.reset);H(h,v->identity.epoch);H(h,v->identity.generation);H(h,v->identity.note);H(h,v->at_sample);H(h,v->active);
  H(h,player.bridge.identities[i].epoch);H(h,player.bridge.identities[i].generation);H(h,player.bridge.identities[i].note);H(h,player.bridge.valid[i]);
  H(h,l->epoch);H(h,l->note);H(h,l->active);H(h,l->leased);H(h,s->note);H(h,s->owner);H(h,s->vab);H(h,s->program);H(h,s->key);H(h,s->valid);token(&h,native.notes[i]);H(h,native.valid[i]);
 }
 bytes(&h,records,sizeof records);bytes(&h,shadow,sizeof shadow);bytes(&h,dirty,sizeof dirty);bytes(&h,kon,sizeof kon);bytes(&h,kof,sizeof kof);bytes(&h,context,sizeof context);return h;
}
static int advance(int mode,uint32_t g,unsigned steps){unsigned i;int r=0;if(mode)return lp2_callback(&player,g,steps,10000,now);for(i=0;i<steps&&!r;i++)r=lp2_step(&player,g,10000,now);return r;}
int main(int argc,char**argv){
 unsigned r,i,total_steps=0,total_callbacks=0,first_calls,first_closes,first_stolen,steps,source_steps,paused,limit=120000;uint32_t g;int mode;
 struct slfo_state initial[24];uint16_t words[24]={0};struct sov_masks masks;struct snv_api api={0,enter,leave,on};struct sr_resident_range range;const struct sr_resident_ticket*ticket=0;uint8_t build[32]={0x65};
 assert(argc==2);mode=atoi(argv[1]);assert(mode==0||mode==1);
 for(i=0;i<24;i++){initial[i].counter=(uint8_t)(i*11);initial[i].timer=(uint16_t)(i+1);}
 assert(!slr_init(&pool,0,initial,words));svl_init(&leases);assert(!svl_session(&leases,1));assert(!svs_init(&shadows,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&shadows,1));assert(!sov_masks_init(&masks,kon,4,kof,4));context[0x26]=1;snv_observer_bind(&leases);assert(!snv_init(&native,&leases,&shadows,masks,api,context,1,2,1));
 assert(!lp2_init(&player,(struct lp_ops){0,no_start,no_step,no_stop,unbind,close_},&pool));range.base=__start_srconst;range.bytes=(uint32_t)(__stop_srconst-__start_srconst);
 assert(!sr_resident_boot_validate(&work.base,&player.base,&technical_bank,catalog_entries,&range,1,1,SR_RESIDENT_SOURCE_PROFILE_V2,build,&ticket));assert(technical_bank.count==65);
 for(r=0;r<65;r++){
  const struct sr_resident_entry*e=catalog_entries+r;first_calls=calls;first_closes=closes;first_stolen=player.base.layer.stolen;source_steps=paused=0;callback_index=0;event_hash=native_hash=value_hash=state_hash=SEED;offs=cancels=value_changes=value_calls=0;memset(events,0,sizeof events);memset(applied,0,sizeof applied);
  assert(!lp2_start(&work,&player,ticket,&technical_bank,e->song,e->assets,1,&native,now));g=player.base.selected.generation;assert(g==r+1&&!sln_tail_mode(&player.base.layer,1));
  for(callback_index=0;callback_index<limit;callback_index++){
   /* Existing nominal native cadence, with a globally retained fraction:
    * 44100 / (88 * 60) source steps per 735 output samples. This still
    * does NOT measure physical callback jitter, CPU load or SPU time. */
   cadence_fraction+=44100;steps=cadence_fraction/(88*60);cadence_fraction%=88*60;assert(steps==8||steps==9);now+=735;
   if(!paused&&calls>first_calls){
    uint64_t before;assert(!lp2_pause(&player,g,1));before=snapshot();assert(!advance(mode,g,steps));assert(snapshot()==before);assert(!lp2_pause(&player,g,0));paused=1;
   }else {int rc=advance(mode,g,steps);if(rc){fprintf(stderr,"record=%u callback=%u rc=%d strict=%u id=%u\n",r,callback_index,rc,player.base.strict.failure,player.base.strict.failed_id);return 2;}source_steps+=steps;}
   H(state_hash,snapshot());
   if(player.base.clock.loops>=2||(!player.base.clock.running&&player.base.clock.ended))break;
  }
  if(callback_index==limit){fprintf(stderr,"record=%u traversal_limit=%u (not PASS)\n",r,limit);return 3;}
  assert(calls>first_calls&&paused);total_steps+=source_steps;total_callbacks+=callback_index+1;
  {unsigned loops=player.base.clock.loops,ended=player.base.clock.ended,quality=player.bridge.quality_flags,stolen=player.base.layer.stolen-first_stolen;uint64_t final=snapshot();assert(!lp2_stop(&player,g,now+1)&&!player.base.selected.pinned);now++;assert(closes==first_closes+1);H(state_hash,snapshot());
   printf("{\"record\":%u,\"generation\":%u,\"callbacks\":%u,\"source_steps\":%u,\"loops\":%u,\"ended\":%u,\"native_onsets\":%u,\"notes\":%u,\"controllers\":%u,\"programs\":%u,\"bends\":%u,\"offs\":%u,\"cancels\":%u,\"pause_resume\":%u,\"stolen\":%u,\"quality_flags\":%u,\"value_calls\":%u,\"value_changes\":%u,\"event_hash\":\"%016"PRIx64"\",\"native_hash\":\"%016"PRIx64"\",\"value_hash\":\"%016"PRIx64"\",\"callback_state_hash\":\"%016"PRIx64"\",\"final_state_hash\":\"%016"PRIx64"\"}\n",r,g,callback_index+1,source_steps,loops,ended,calls-first_calls,events[1],events[2],events[3],events[4],offs,cancels,paused,stolen,quality,value_calls,value_changes,event_hash,native_hash,value_hash,state_hash,final);
  }
 }
 printf("{\"status\":\"PASS\",\"registrations\":65,\"starts_and_closes\":%u,\"native_onsets\":%u,\"source_steps\":%u,\"callbacks\":%u,\"immutable_host_section_bytes\":%u}\n",closes,calls,total_steps,total_callbacks,range.bytes);return 0;
}
