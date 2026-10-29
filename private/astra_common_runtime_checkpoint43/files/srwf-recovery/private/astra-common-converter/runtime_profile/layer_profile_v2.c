#include "layer_profile_v2.h"
/* Existing gain/control/table ABI; source LFO and final pitch are external. */
static unsigned gain(unsigned a){unsigned m;if(a>1023)a=1023;m=(a&63)^127;return ((m<<14)/127)>>(a>>6);}
static const struct slp_bend* bend_find(const struct slp_profile*p,int word){
 uint32_t lo=0,hi=p->bend_count;while(lo<hi){uint32_t mid=lo+(hi-lo)/2;if(p->bends[mid].word<word)lo=mid+1;else hi=mid;}
 return lo<p->bend_count&&p->bends[lo].word==word?&p->bends[lo]:0;
}
static int source_word(unsigned value,unsigned range){return ((int)value-64)*4*(int)(range==13?24:range);}
int slp2_init(struct slp_state*out,const struct slp_profile*p){
 uint32_t i;unsigned j;
 if(!out||!p||!p->regions||!p->keys||!p->bends||!p->velocity||!p->program_ranges||
    !p->region_count||p->region_count>65536||!p->key_count||p->key_count>100000||
    !p->bend_count||p->bend_count>1792||!p->program_count||p->program_count>128||!p->velocity_count||p->velocity_count>256)return -1;
 for(i=0;i<p->bend_count;i++)if(!p->bends[i].q12||(i&&p->bends[i-1].word>=p->bends[i].word))return -1;
 if(!bend_find(p,0)||bend_find(p,0)->q12!=4096)return -1;
 for(i=0;i<p->program_count;i++){
  if(p->program_ranges[i]>13)return -1;
  for(j=0;j<128;j++)if(!bend_find(p,source_word(j,p->program_ranges[i])))return -1;
 }
 for(i=0;i<p->velocity_count;i++)for(j=0;j<128;j++)if(!p->velocity[i][j]||p->velocity[i][j]>127)return -1;
 for(i=0;i<p->region_count;i++){
  const struct slp_region*r=&p->regions[i];
  if(r->program>=p->program_count||r->low>r->high||r->high>127||r->pan>31||r->direct>7||r->velocity>=p->velocity_count||255-r->tl+r->bias<0||255-r->tl+r->bias>255)return -1;
  /* All packed source LFO freq/depth/wave values are admitted. Their runtime
   * computation/gating is supplied explicitly to slp2_values, never guessed. */
 }
 for(i=0;i<p->key_count;i++){
  const struct slp_keyfit*k=&p->keys[i];uint32_t id=(uint32_t)k->region*128+k->key;
  if(k->region>=p->region_count||k->key>127||k->key<p->regions[k->region].low||k->key>p->regions[k->region].high)return -1;
  if(i&&((uint32_t)p->keys[i-1].region*128+p->keys[i-1].key)>=id)return -1;
 }
 /* Validation is complete. Byte stores avoid freestanding memset/memcpy
  * helpers and leave no failure path after the first output write. */
 for(i=0;i<sizeof *out;i++)((volatile uint8_t*)out)[i]=0;
 out->profile=p;out->master_left=out->master_right=127;
 for(i=0;i<16;i++){out->channels[i].volume=out->channels[i].expression=out->channels[i].combined=127;out->channels[i].pan=255;}
 return 0;
}
int slp2_control(void*ctx,const struct sfl_event*e){
 struct slp_state*s=ctx;struct slp_channel*c;
 if(!s||!s->profile||!e||e->channel>=16)return -1;
 c=&s->channels[e->channel];
 if(c->program>=s->profile->program_count)return -1;
 if(e->kind==SFL_PROGRAM){if(e->program>127)return -1;if(e->program<s->profile->program_count)c->program=e->program;return 0;}
 if(e->value>127)return -1;
 if(e->kind==SFL_BEND){c->bend_word=(int16_t)source_word(e->value,s->profile->program_ranges[c->program]);return 0;}
 if(e->kind!=SFL_CONTROLLER)return -1;
 switch(e->controller){
 /* Examined source dispatch 0x2c5c: diagnostic-only, no musical state. */
 case 0:case 5:case 6:case 98:case 99:return 0;
 case 32:return e->value?-1:0;case 1:return 1;
 case 7:c->volume=e->value;break;case 11:c->expression=e->value;break;
 case 10:c->pan=(uint8_t)(e->value<64?31-e->value/4:e->value/4-16);return 0;
 default:return -1;}
 c->combined=(uint8_t)((c->volume*c->expression)>>7);return 0;
}
int slp2_onset_mod(const struct slp_state*s,uint16_t region){if(!s||!s->profile||region>=s->profile->region_count)return -1;return (s->profile->regions[region].lfo&1)?0:1;}
int slp2_values(const struct slp_state*s,const struct sfl_event*e,unsigned pitch,unsigned amp,struct svs_values*out){
 const struct slp_profile*p;const struct slp_region*r;const struct slp_channel*c;
 const struct slp_keyfit*k;struct svs_values v;uint32_t lo=0,hi,id;unsigned tl,raw,left,right,quiet,pan;int base;
 if(!s||!(p=s->profile)||!e||!out||e->kind!=SFL_NOTE||e->region>=p->region_count||e->channel>=16||!e->velocity||e->velocity>127||!pitch||pitch>0x3fff||amp>254||s->master_left>127||s->master_right>127)return -1;
 r=&p->regions[e->region];c=&s->channels[e->channel];
 if(e->program!=r->program||e->sample!=r->sample||e->key<r->low||e->key>r->high)return -1;
 if(c->volume>127||c->expression>127||c->combined>127||c->program>=p->program_count||(c->pan!=255&&c->pan>31)||!bend_find(p,c->bend_word))return -1;
 id=(uint32_t)e->region*128+e->key;hi=p->key_count;
 while(lo<hi){uint32_t mid=lo+(hi-lo)/2;if((uint32_t)p->keys[mid].region*128+p->keys[mid].key<id)lo=mid+1;else hi=mid;}
 if(lo>=p->key_count)return -1;
 k=&p->keys[lo];if(k->region!=e->region||k->key!=e->key)return -1;
 base=255-r->tl+r->bias;raw=(p->velocity[r->velocity][e->velocity]*(unsigned)base)>>8;raw=(raw*c->combined)>>6;if(raw>255)raw=255;tl=255-raw;
 raw=gain(tl*4+amp);raw=r->direct?raw>>(7-r->direct):0;pan=c->pan==255?r->pan:c->pan;
 quiet=raw>>((pan&15)/2);if(pan&1)quiet-=quiet>>2;if((pan&15)==15)quiet=0;
 left=(pan&16)?raw:quiet;right=(pan&16)?quiet:raw;if(left>0x3fff)left=0x3fff;if(right>0x3fff)right=0x3fff;
 v.left=(uint16_t)(left*s->master_left/127);v.right=(uint16_t)(right*s->master_right/127);v.pitch=(uint16_t)pitch;v.adsr1=k->adsr1;v.adsr2=k->adsr2;*out=v;return 0;
}
