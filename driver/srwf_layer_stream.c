#include "srwf_layer_stream.h"
static uint32_t le32(const uint8_t *p) {
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static uint16_t le16(const uint8_t *p) {
 return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));
}
static int read_vlq(const struct sfl_stream *s,uint32_t *pos,uint32_t *value) {
 unsigned i; uint32_t v=0; uint8_t b;
 for(i=0;i<5;i++) {
  if(*pos>=s->size)return 0;
  b=s->data[(*pos)++];
  if((i==0&&b==0x80)||v>(UINT32_MAX>>7))return 0;
  v=(v<<7)|(b&127u);
  if(!(b&128u)){*value=v;return 1;}
 }
 return 0;
}
void sfl_begin(struct sfl_cursor *c) {
 if(c){c->offset=28;c->index=0;c->tick=0;}
}
int sfl_next(const struct sfl_stream *s,struct sfl_cursor *c,struct sfl_event *out) {
 struct sfl_cursor t; struct sfl_event e={0};
 const uint8_t *p; uint32_t d,n; uint8_t tag;
 if(!s||!c||!out||!s->data||!s->regions||s->size<28||
    !s->region_count||s->region_count>65536u||!s->programs||s->programs>128||
    !s->samples||s->samples>256||c->offset<28||c->offset>s->size||
    c->index>s->count||c->tick>s->end_tick)return SFL_ERROR;
 if(c->index==s->count)return c->offset==s->size?SFL_END:SFL_ERROR;
 t=*c;
 if(!read_vlq(s,&t.offset,&d)||d>s->end_tick-t.tick||t.offset>=s->size)return SFL_ERROR;
 t.tick+=d;e.tick=t.tick;tag=s->data[t.offset++];e.kind=tag>>4;e.channel=tag&15;
 switch(e.kind) {
 case SFL_NOTE:n=8;break;
 case SFL_CONTROLLER:n=2;break;
 case SFL_PROGRAM:n=1;break;
 case SFL_BEND:n=2;break;
 case SFL_TEMPO:if(tag!=0x50)return SFL_ERROR;n=4;break;
 default:return SFL_ERROR;
 }
 if(n>s->size-t.offset)return SFL_ERROR;
 p=s->data+t.offset;t.offset+=n;
 switch(e.kind) {
 case SFL_NOTE:
  e.key=p[0];e.velocity=p[1];e.program=p[2];e.sample=p[3];
  e.pitch=le16(p+4);e.region=le16(p+6);
  if(e.key>127||!e.velocity||e.velocity>127||e.program>=s->programs||
     e.sample>=s->samples||!e.pitch||e.pitch>0x3fff||e.region>=s->region_count||
     s->regions[e.region].program!=e.program||s->regions[e.region].sample!=e.sample)
   return SFL_ERROR;
  if(!read_vlq(s,&t.offset,&e.duration)||!e.duration||e.duration>UINT32_MAX-t.tick)
   return SFL_ERROR;
  break;
 case SFL_CONTROLLER:
  e.controller=p[0];e.value=p[1];if(e.controller>127||e.value>127)return SFL_ERROR;break;
 case SFL_PROGRAM:
  e.program=p[0];if(e.program>127)return SFL_ERROR;break;
 case SFL_BEND:
  d=le16(p);if(d>127)return SFL_ERROR;e.value=(uint8_t)d;break;
 case SFL_TEMPO:
  e.tempo=le32(p);if(!e.tempo)return SFL_ERROR;break;
 default:return SFL_ERROR;
 }
 t.index++;
 if(t.index==s->count&&t.offset!=s->size)return SFL_ERROR;
 *c=t;*out=e;return SFL_EVENT;
}
int sfl_open(struct sfl_stream *out,const uint8_t *data,uint32_t size,
             uint16_t programs,uint16_t samples,const struct sfl_region *regions,
             uint32_t region_count) {
 struct sfl_stream s;struct sfl_cursor c;struct sfl_event e;uint32_t i;int r;
 if(!out||!data||size<28||!regions||!region_count||region_count>65536u||
    !programs||programs>128||!samples||samples>256)return SFL_ERROR;
 if(data[0]!='S'||data[1]!='F'||data[2]!='S'||data[3]!='C'||
    le32(data+4)!=2||le32(data+24)!=size-28)return SFL_ERROR;
 for(i=0;i<region_count;i++)
  if(regions[i].program>=programs||regions[i].sample>=samples)return SFL_ERROR;
 s.data=data;s.regions=regions;s.size=size;s.programs=programs;s.samples=samples;
 s.region_count=region_count;s.ppqn=le32(data+8);s.loop_start=le32(data+12);
 s.end_tick=le32(data+16);s.count=le32(data+20);
 if(!s.ppqn||!s.end_tick||s.count>100000u||s.count>(size-28)/3u||
    (s.loop_start!=UINT32_MAX&&s.loop_start>=s.end_tick))return SFL_ERROR;
 sfl_begin(&c);do{r=sfl_next(&s,&c,&e);}while(r==SFL_EVENT);
 if(r!=SFL_END)return SFL_ERROR;
 *out=s;return 0;
}
