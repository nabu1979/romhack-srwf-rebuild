#include "source_metadata.h"
#include "scsp_lfo.h"
typedef char slm_region_must_be_16_bytes[(sizeof(struct slm_region)==16)?1:-1];
static int meta_ok(const struct slm_region*m){
 return m&&m->ratio_numerator&&m->ratio_denominator&&m->unity_key<=127&&
  !(m->flags&~SLM_FIXED_SOURCE_TRAJECTORY)&&
  ((m->flags&SLM_FIXED_SOURCE_TRAJECTORY)?(m->fixed_key<=127&&m->fixed_spu_pitch&&m->fixed_spu_pitch<=16383&&!(m->hardware_lfo&0x00e7)):(!m->fixed_key&&!m->fixed_spu_pitch));
}
int slm_validate(const struct slm_region*m,const struct slp_region*r){
 uint16_t expected;
 if(!meta_ok(m)||!r||r->low>r->high||r->high>127)return -1;
 expected=(uint16_t)(((r->lfo>>11)<<10)|(((r->lfo>>1)&3)<<8)|(((r->lfo>>8)&7)<<5)|(((r->lfo>>3)&3)<<3)|((r->lfo>>5)&7));
 /* All currently converted F regions have reset_on_key_on=false. */
 if(m->hardware_lfo!=expected)return -1;
 if((m->flags&SLM_FIXED_SOURCE_TRAJECTORY)&&(r->low!=m->fixed_key||r->high!=m->fixed_key))return -1;
 return 0;
}
int slm_source(const struct srp_tables*t,const struct slm_region*m,unsigned key,int bend,struct slm_input*out){
 struct slm_input x;uint16_t target;uint32_t step;
 if(!out||!meta_ok(m)||((m->flags&SLM_FIXED_SOURCE_TRAJECTORY)&&(key!=m->fixed_key||bend)))return -1;
 if(srp_register(t,key,m->unity_key,m->fine_units,bend,&x.source_pitch))return -1;
 x.ratio_numerator=m->ratio_numerator;x.ratio_denominator=m->ratio_denominator;x.hardware_lfo=m->hardware_lfo;
 if(m->flags&SLM_FIXED_SOURCE_TRAJECTORY){
  step=((1024u^(x.source_pitch&2047u))<<(((x.source_pitch>>11)&15u)^8u))>>4;
  if(slfo_spu_pitch(step,x.ratio_numerator,x.ratio_denominator,&target)||target!=m->fixed_spu_pitch)return -1;
 }
 *out=x;return 0;
}
