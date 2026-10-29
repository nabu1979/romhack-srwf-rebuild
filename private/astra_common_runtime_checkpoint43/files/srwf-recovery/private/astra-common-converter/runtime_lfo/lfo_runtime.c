#include "lfo_runtime.h"
/* Freestanding bounded copies: avoid compiler-emitted libc helpers. */
static void copy_bytes(void *out,const void *in,unsigned n){volatile uint8_t*d=out;const volatile uint8_t*s=in;unsigned i;for(i=0;i<n;i++)d[i]=s[i];}
static void zero_bytes(void *out,unsigned n){volatile uint8_t*d=out;unsigned i;for(i=0;i<n;i++)d[i]=0;}
static int valid_id(struct slr_identity x){return x.epoch&&x.generation&&x.note;}
static int same_id(struct slr_identity a,struct slr_identity b){return a.epoch==b.epoch&&a.generation==b.generation&&a.note==b.note;}
static int advance(struct slr_voice*v,uint32_t now){
 uint32_t delta=now-v->at_sample;
 /* Modular clock: one positive span must be below2^31 samples. A backwards
  * caller clock fails; no wrap/paused-host guess is silently applied. */
 if(delta>0x7fffffffu)return -1;
 if(slfo_advance(&v->oscillator,&v->config,delta))return -1;
 v->at_sample=now;return 0;
}
static struct slr_voice* own(struct slr_pool*p,unsigned voice,struct slr_identity id){
 if(!p||!p->initialized||voice>=SLR_VOICES||!valid_id(id)||!p->voices[voice].active||!same_id(p->voices[voice].identity,id))return 0;
 return &p->voices[voice];
}
int slr_init(struct slr_pool*out,uint32_t now,const struct slfo_state s[SLR_VOICES],const uint16_t words[SLR_VOICES]){
 struct slr_pool p;unsigned i;
 if(!out||!s||!words)return -1;
 zero_bytes(&p,sizeof p);
 for(i=0;i<SLR_VOICES;i++){
  if(slfo_decode(words[i],&p.voices[i].config))return -1;
  p.voices[i].oscillator=s[i];p.voices[i].at_sample=now;
 }
 p.initialized=1;copy_bytes(out,&p,sizeof p);return 0;
}
int slr_claim(struct slr_pool*p,unsigned voice,struct slr_identity id,uint32_t now,uint16_t word){
 struct slr_voice v;struct slfo_config cfg;
 if(!p||!p->initialized||voice>=SLR_VOICES||!valid_id(id)||slfo_decode(word,&cfg))return -1;
 copy_bytes(&v,&p->voices[voice],sizeof v);if(v.identity.epoch&&id.epoch<=v.identity.epoch)return -1;
 if(advance(&v,now))return -1;
 v.config=cfg;v.identity=id;v.active=1;copy_bytes(&p->voices[voice],&v,sizeof v);return 0;
}
int slr_evaluate(struct slr_pool*p,unsigned voice,struct slr_identity id,uint32_t now,uint16_t pitch,unsigned enabled,uint32_t rn,uint32_t rd,struct slr_values*out){
 struct slr_voice*v=own(p,voice,id),next;struct slfo_state copy;struct slfo_values native;struct slr_values result;int rc;
 if(!v||!out||enabled>1)return -1;
 copy_bytes(&next,v,sizeof next);if(advance(&next,now))return -1;copy=next.oscillator;
 /* F has no noise; a source slot's global LFSR history cannot be inferred from
  * a target note. Refuse it here despite the low-level arithmetic supporting it. */
 if((enabled&&next.config.pitch_depth&&next.config.pitch_wave==3)||(enabled&&next.config.amp_depth&&next.config.amp_wave==3))return -1;
 if(slfo_sample(&copy,&next.config,pitch,0,enabled,&native))return -1;
 rc=slfo_spu_pitch(native.source_step_q14,rn,rd,&result.spu_pitch);if(rc)return rc;
 result.source_amp_attenuation=native.amp_attenuation;result.source_pitch_add=native.pitch_add;result.source_step_q14=native.source_step_q14;
 copy_bytes(v,&next,sizeof next);*out=result;return 0;
}
int slr_retire(struct slr_pool*p,unsigned voice,struct slr_identity id,uint32_t now){
 struct slr_voice*v=own(p,voice,id),next;
 if(!v)return -1;
 copy_bytes(&next,v,sizeof next);if(advance(&next,now))return -1;next.active=0;copy_bytes(v,&next,sizeof next);return 0;
}
int slr_next_square_edge(struct slr_pool*p,unsigned voice,struct slr_identity id,uint32_t now,unsigned enabled,uint32_t*out){
 struct slr_voice*v=own(p,voice,id),next;unsigned ticks,timer,period;
 if(!v||!out||enabled>1)return -1;
 copy_bytes(&next,v,sizeof next);if(advance(&next,now))return -1;
 if(!enabled||!next.config.pitch_depth||next.config.pitch_wave!=1||next.config.reset){*out=UINT32_MAX;copy_bytes(v,&next,sizeof next);return 0;}
 period=slfo_period(next.config.frequency);timer=next.oscillator.timer?next.oscillator.timer:65536;
 ticks=next.oscillator.counter<128?128-next.oscillator.counter:256-next.oscillator.counter;
 *out=timer+(ticks-1)*period;copy_bytes(v,&next,sizeof next);return 0;
}
