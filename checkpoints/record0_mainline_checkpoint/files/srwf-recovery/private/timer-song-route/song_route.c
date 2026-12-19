#include "song_route.h"
static int eq(const uint8_t*a,const uint8_t*b,unsigned n){unsigned i;for(i=0;i<n;i++)if(a[i]!=b[i])return 0;return 1;}
int sr_validate(const struct sr_bank*b){uint32_t i,j;struct sfsc_stream old;struct sfl_stream layer;struct slp_state profile;
 if(!b||!b->songs||!b->count||b->count>80)return SR_INVALID;
 for(i=0;i<b->count;i++){const struct sr_song*s=b->songs+i;
  if(!s->score||s->score_size<28||!s->programs||s->programs>128||!s->samples||s->samples>256)return SR_INVALID;
  for(j=0;j<i;j++)if(b->songs[j].route_id==s->route_id)return SR_INVALID;
  if(s->kind==SR_LEGACY_V1){
   /* Accepted legacy arithmetic remains fixed. Never claim arbitrary tables
    * work just because counts happen to match. Only verified Mio route31. */
   if(s->route_id!=31||s->programs!=12||s->samples!=21||s->profile||s->regions||s->region_count||sfsc_open(&old,s->score,s->score_size,12,21)||old.ppqn!=44100)return SR_INVALID;
  }else if(s->kind==SR_LAYER_V2){
   if(!s->profile||s->profile->program_count!=s->programs||s->profile->region_count!=s->region_count||slp_init(&profile,s->profile)||sfl_open(&layer,s->score,s->score_size,s->programs,s->samples,s->regions,s->region_count))return SR_INVALID;
   for(j=0;j<s->region_count;j++)if(s->regions[j].program!=s->profile->regions[j].program||s->regions[j].sample!=s->profile->regions[j].sample)return SR_INVALID;
  }else return SR_INVALID;
 }return 0;
}
int sr_resolve(const struct sr_bank*b,const uint8_t*q,uint32_t size,const struct sr_song**out){
 static const uint8_t seq[20]={'p','Q','E','S',0,0,0,1,0,96,7,161,32,4,2,0,255,47,0,0};
 const uint8_t*m;uint16_t id;uint32_t i;if(!b||!b->songs||!b->count||b->count>80||!q||!out)return SR_INVALID;
 if(size<28)return SR_NATIVE;m=q+20;if(!eq(m,(const uint8_t*)"SFTR",4))return SR_NATIVE;
 if(!eq(q,seq,20))return SR_INVALID;
 if(m[4]==1){if(m[5]!=31||m[6]!=0||m[7]!=0xa7)return SR_INVALID;id=31;}
 else if(m[4]==2){id=(uint16_t)(m[5]|((uint16_t)m[6]<<8));if(m[7]!=(uint8_t)(0xa7^m[5]^m[6]))return SR_INVALID;}
 else return SR_INVALID;
 for(i=0;i<b->count;i++)if(b->songs[i].route_id==id){if(m[4]==1&&b->songs[i].kind!=SR_LEGACY_V1)return SR_INVALID;*out=b->songs+i;return SR_SELECTED;}
 return SR_INVALID;
}
int sr_pin(struct sr_selection*s,const struct sr_bank*b,const struct sr_song*d){uint32_t i;if(!s||!b||!b->songs||!b->count||b->count>80||!d||s->pinned||s->generation==UINT32_MAX)return SR_BUSY;
 for(i=0;i<b->count;i++)if(d==b->songs+i){s->generation++;s->bank=b;s->song=d;s->pinned=1;return 0;}return SR_INVALID;}
int sr_release(struct sr_selection*s,uint32_t g,int retired){if(!s||!s->pinned||s->generation!=g||!retired)return SR_BUSY;s->pinned=0;s->bank=0;s->song=0;return 0;}
