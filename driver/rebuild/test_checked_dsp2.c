/* Private source-derived score/profile fixture: never an audio or game test. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "layer_profile_v2.h"
struct slp2_effect_entry { uint32_t left_q16,right_q16; uint8_t active,expected_pan,minimum_tl; };
struct slp2_effect { const struct slp2_effect_entry *entries; uint32_t count,policy; };
int slp2_values_effect(const struct slp_state*,const struct sfl_event*,unsigned,unsigned,const struct slp2_effect*,struct svs_values*);
int srwf_legacy_values(const struct slp_state*,const struct sfl_event*,unsigned,unsigned,struct svs_values*);
extern const struct slp_profile record10_profile;
extern const struct slp2_effect record_effect;
static unsigned char *readfile(const char *p,uint32_t *n){FILE *f=fopen(p,"rb");long len;unsigned char *b;assert(f&&!fseek(f,0,SEEK_END));len=ftell(f);assert(len>0&&len<1000000&&!fseek(f,0,SEEK_SET));b=malloc((size_t)len);assert(b&&fread(b,1,(size_t)len,f)==(size_t)len&&!fclose(f));*n=(uint32_t)len;return b;}
int main(int argc,char **argv){struct slp_state state;struct sfl_region regions[23];struct sfl_stream first,steady;struct sfl_cursor cursor;struct sfl_event e;struct svs_values a,b;uint32_t n1,n2;unsigned char *f,*s;unsigned i,cycle,active=0,total=0,controls=0; struct svs_values v; struct slp_profile foreign; struct slp_state foreign_state;int rc;
 assert(argc==3&&record10_profile.region_count==23&&record_effect.count==23);for(i=0;i<23;i++){regions[i].program=record10_profile.regions[i].program;regions[i].sample=record10_profile.regions[i].sample;}
 f=readfile(argv[1],&n1);s=readfile(argv[2],&n2);assert(!sfl_open(&first,f,n1,record10_profile.program_count,21,regions,23));assert(!sfl_open(&steady,s,n2,record10_profile.program_count,21,regions,23));assert(!slp2_init(&state,&record10_profile));
 for(cycle=0;cycle<6;cycle++){struct sfl_stream *stream=cycle?&steady:&first;sfl_begin(&cursor);while((rc=sfl_next(stream,&cursor,&e))==SFL_EVENT){
  if(e.kind==SFL_NOTE){total++; assert(!slp2_values(&state,&e,4096,0,&v)); assert(!slp2_values_effect(&state,&e,4096,0,&record_effect,&a)); assert(!memcmp(&v,&a,sizeof v)); assert(!slp2_values(&state,&e,4096,254,&v)); assert(!slp2_values_effect(&state,&e,4096,254,&record_effect,&a)); assert(!memcmp(&v,&a,sizeof v)); foreign=record10_profile; foreign_state=state; foreign_state.profile=&foreign; assert(!slp2_values(&foreign_state,&e,4096,0,&v)); assert(!srwf_legacy_values(&foreign_state,&e,4096,0,&a)); assert(!memcmp(&v,&a,sizeof v)); assert(!slp2_values_effect(&state,&e,4096,0,&record_effect,&a));assert(!slp2_values_effect(&state,&e,4096,254,&record_effect,&b));if(record_effect.entries[e.region].active)active++;else {assert(!slp2_values(&state,&e,4096,0,&b));assert(!memcmp(&a,&b,sizeof a));}}
  else {rc=slp2_control(&state,&e);assert(rc==0||rc==1);controls++;}
 }assert(rc==SFL_END);}
 free(f);free(s);printf("record10 checked sidecar on first+5 steady score traversals: %u note events, %u active effect rows, %u controls PASS; no tail/timing/audio claim\n",total,active,controls);return 0;}
