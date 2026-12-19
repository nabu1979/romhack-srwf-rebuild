#include "lfo_player.h"
static void zero_bytes(void*p,unsigned n){volatile uint8_t*d=p;while(n--)*d++=0;}
static void copy_bytes(void*p,const void*q,unsigned n){volatile uint8_t*d=p;const volatile uint8_t*s=q;while(n--)*d++=*s++;}
void slp2_native_init(struct slp2_native*b){if(b)zero_bytes(b,sizeof *b);}
static int clock_ok(const struct slr_pool*p,uint32_t now){
 unsigned i;if(!p||!p->initialized)return 0;
 for(i=0;i<24;i++)if(now-p->voices[i].at_sample>0x7fffffffu)return 0;
 return 1;
}
static int present(const struct slp2_native*b){
 return b&&b->adapter&&b->state&&b->state->profile&&b->pool&&b->metadata&&b->tables&&b->generation&&b->adapter->bound&&b->adapter->generation==b->generation;
}
static int input(const struct slp2_native*b,const struct sfl_event*e,struct slm_input*out){
 if(!present(b)||!e||e->kind!=SFL_NOTE||e->channel>=16||e->region>=b->state->profile->region_count)return -1;
 return slm_source(b->tables,&b->metadata[e->region],e->key,b->state->channels[e->channel].bend_word,out);
}
/* All source non-noise PLFO waveforms attain the same signed wave extremes.
 * These counters select each waveform's extrema before RunLFO. Monotonic
 * step->SPU conversion means the two endpoints bound every possible slot phase.
 * Check disabled modulation too; keyfit/gain/ALFO endpoints remain pure. */
static int preflight(void*ctx,const struct sfl_event*e,uint32_t id){
 struct slp2_native*b=ctx;struct slm_input in;struct slfo_config cfg;
 struct slfo_state state;struct slfo_values lfo;struct svs_values values;
 static const uint8_t extrema[3][2]={{126,128},{0,128},{63,191}};
 unsigned i;uint16_t pitch;
 if(!id||input(b,e,&in)||!clock_ok(b->pool,b->at_sample)||slfo_decode(in.hardware_lfo,&cfg))return -1;
 if((cfg.pitch_depth&&cfg.pitch_wave==3)||(cfg.amp_depth&&cfg.amp_wave==3))return -1;
 for(i=0;i<3;i++){
  state.counter=(uint8_t)(i<2&&cfg.pitch_wave<3?extrema[cfg.pitch_wave][i]:0);state.timer=1;
  if(slfo_sample(&state,&cfg,in.source_pitch,0,i<2,&lfo)||slfo_spu_pitch(lfo.source_step_q14,in.ratio_numerator,in.ratio_denominator,&pitch)||
     slp2_values(b->state,e,pitch,i==1?254:0,&values))return -1;
 }
 return 0;
}
static int evaluate(struct slp2_native*b,const struct sfl_event*e,unsigned voice,unsigned wheel,struct svs_values*out){
 struct slm_input in;struct slr_values lfo;int onset;
 if(voice>=24||!b->valid[voice]||wheel>1||input(b,e,&in))return -1;
 onset=slp2_onset_mod(b->state,e->region);if(onset<0)return -1;
 if(slr_evaluate(b->pool,voice,b->identities[voice],b->at_sample,in.source_pitch,onset?1:wheel,in.ratio_numerator,in.ratio_denominator,&lfo))return -1;
 return slp2_values(b->state,e,lfo.spu_pitch,lfo.source_amp_attenuation,out);
}
static int allocated(void*ctx,const struct sfl_event*e,uint32_t id,struct svl_token token,struct svs_values*out){
 struct slp2_native*b=ctx;struct slm_input in;struct slr_identity identity;
 if(token.voice>=24||!token.epoch||!token.session||token.note!=id||input(b,e,&in))return -1;
 identity.epoch=token.epoch;identity.generation=token.session;identity.note=id;
 if(slr_claim(b->pool,token.voice,identity,b->at_sample,in.hardware_lfo))return -1;
 copy_bytes(&b->identities[token.voice],&identity,sizeof identity);b->valid[token.voice]=1;
 return evaluate(b,e,token.voice,0,out);
}
static int current(void*ctx,const struct sfl_event*e,uint32_t id,unsigned wheel,struct svs_values*out){
 struct slp2_native*b=ctx;unsigned i;if(!present(b))return -1;
 for(i=0;i<24;i++)if(b->valid[i]&&b->identities[i].note==id)return evaluate(b,e,i,wheel,out);
 return -1;
}
static int retire(void*ctx,uint32_t id){
 struct slp2_native*b=ctx;unsigned i;if(!present(b))return -1;
 for(i=0;i<24;i++)if(b->valid[i]&&b->identities[i].note==id){
  struct slr_voice*v=&b->pool->voices[i];struct slr_identity x=b->identities[i];
  /* A newer owner is never retired by a stale song/token. */
  if(v->active&&v->identity.epoch==x.epoch&&v->identity.generation==x.generation&&v->identity.note==x.note){
   if(slr_retire(b->pool,i,x,b->at_sample))return -1;
  }
  b->valid[i]=0;
 }
 return 0;
}
static int no_implicit(void*ctx,const struct sfl_event*e,struct svs_values*out){(void)ctx;(void)e;(void)out;return -1;}
static int control(void*ctx,const struct sfl_event*e){struct slp2_native*b=ctx;if(!present(b))return -1;return slp2_control(b->state,e);}
static const struct sln_calculated_values callbacks={preflight,allocated,current,retire};
int slp2_native_bind(struct slp2_native*b,struct sln_adapter*a,struct snv_binding*n,
 const struct sln_region*r,uint32_t count,struct slp_state*s,const struct slm_region*m,
 const struct srp_tables*t,struct slr_pool*p,uint32_t g,uint32_t now){
 struct slp_state validate;struct sln_values values;uint32_t i,fastest=0,flags=7;
 if(!b||!a||!n||!r||!s||!s->profile||!m||!t||!t->packed_octave||!t->fns||t->packed_count!=192||t->fns_count!=1536||!clock_ok(p,now)||count!=s->profile->region_count||slp2_init(&validate,s->profile))return -1;
 if(b->adapter&&b->adapter->bound)return -1;
 for(i=0;i<count;i++){
  const struct slp_region*q=&s->profile->regions[i];struct slfo_config cfg;unsigned period;
  if(r[i].source_program!=q->program||r[i].sample!=q->sample||r[i].key_low!=q->low||r[i].key_high!=q->high||slm_validate(&m[i],q)||slfo_decode(m[i].hardware_lfo,&cfg))return -1;
  if((cfg.pitch_depth&&cfg.pitch_wave==3)||(cfg.amp_depth&&cfg.amp_wave==3))return -1;
  if(cfg.pitch_depth||cfg.amp_depth){period=256u*slfo_period(cfg.frequency);if(!fastest||period<fastest)fastest=period;if(44100u>30u*period)flags|=SLP2_LFO_ABOVE_60HZ_NYQUIST;}
 }
 values.context=b;values.note=no_implicit;values.control=control;
 if(sln_bind(a,n,r,count,values,g))return -1;
 zero_bytes(b,sizeof *b);b->adapter=a;b->state=s;b->pool=p;b->metadata=m;b->tables=t;b->generation=g;b->at_sample=now;b->quality_flags=flags;b->fastest_period_samples=fastest;
 /* Idle validated by bind, no callback/asynchronous mutation between calls. */
 return sln_calculated_values(a,&callbacks);
}
int slp2_native_clock(struct slp2_native*b,uint32_t g,uint32_t now){
 if(!present(b)||g!=b->generation||now-b->at_sample>0x7fffffffu||!clock_ok(b->pool,now))return -1;
 b->at_sample=now;return 0;
}
int slp2_native_refresh(struct slp2_native*b,uint32_t g,uint32_t now){
 if(slp2_native_clock(b,g,now))return -1;
 return sln_refresh_calculated(b->adapter,g);
}
