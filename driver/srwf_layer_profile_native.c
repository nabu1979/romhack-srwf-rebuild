#include "srwf_layer_profile_native.h"
static int no_implicit_state(void*ctx,const struct sfl_event*e,struct svs_values*v){(void)ctx;(void)e;(void)v;return -1;}
static int calculate(void*ctx,const struct sfl_event*e,uint32_t id,unsigned wheel,uint32_t phase,struct svs_values*v){
 struct slp_state*s=ctx;int onset;(void)id;
 if(!e||wheel>1)return -1;
 onset=slp_onset_mod(s,e->region);if(onset<0)return -1;
 return slp_values(s,e,onset?1:wheel,phase,v);
}
int slp_native_bind(struct sln_adapter*a,struct snv_binding*n,const struct sln_region*r,uint32_t count,struct slp_state*s,uint32_t g){
 uint32_t i;struct sln_values v;
 if(!s||!s->profile||!r||count!=s->profile->region_count)return -1;
 for(i=0;i<count;i++){
  const struct slp_region*p=&s->profile->regions[i];
  if(r[i].source_program!=p->program||r[i].sample!=p->sample||r[i].key_low!=p->low||r[i].key_high!=p->high)return -1;
 }
 v.context=s;v.note=no_implicit_state;v.control=slp_control;
 if(sln_bind(a,n,r,count,v,g))return -1;
 /* Binding just verified idle; no callbacks run between bind and setter. */
 return sln_state_values(a,calculate);
}
