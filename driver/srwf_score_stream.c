#include "srwf_score_stream.h"
static uint32_t u32(const uint8_t *p) {
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static uint16_t u16(const uint8_t *p) { return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8)); }
static int vlq(const struct sfsc_stream *s,uint32_t *p,uint32_t *v) {
 unsigned i; uint32_t n=0; uint8_t c;
 for(i=0;i<5;i++) {
  if(*p>=s->size)return 0;
  c=s->data[(*p)++];
  if(n>(UINT32_MAX>>7))return 0;
  n=(n<<7)|(c&127u);
  if(!(c&128u)){*v=n;return 1;}
 }
 return 0;
}
void sfsc_begin(struct sfsc_cursor *c) { if(c){c->offset=28;c->index=0;c->tick=0;} }
int sfsc_next(const struct sfsc_stream *s,struct sfsc_cursor *c,struct sfsc_event *out) {
 struct sfsc_cursor t; struct sfsc_event e={0}; uint32_t d,n; uint8_t tag; const uint8_t *p;
 if(!s||!c||!out||!s->data||s->size<28||c->offset<28||c->offset>s->size||c->index>s->count||c->tick>s->end_tick)return SFSC_ERROR;
 if(c->index==s->count)return c->offset==s->size?SFSC_END:SFSC_ERROR;
 t=*c;
 if(!vlq(s,&t.offset,&d)||d>s->end_tick-t.tick||t.offset>=s->size)return SFSC_ERROR;
 t.tick+=d;e.tick=t.tick;tag=s->data[t.offset++];e.kind=tag>>4;e.channel=tag&15;
 switch(e.kind){case SFSC_NOTE:n=6;break;case SFSC_CONTROLLER:n=2;break;case SFSC_PROGRAM:n=1;break;case SFSC_BEND:n=2;break;case SFSC_TEMPO:if(tag!=0x50)return SFSC_ERROR;n=4;break;default:return SFSC_ERROR;}
 if(n>s->size-t.offset)return SFSC_ERROR;
 p=s->data+t.offset;t.offset+=n;
 switch(e.kind){
 case SFSC_NOTE:
  e.key=p[0];e.velocity=p[1];e.program=p[2];e.sample=p[3];e.pitch=u16(p+4);
  if(e.key>127||e.velocity>127||e.program>=s->programs||e.sample>=s->samples||!e.pitch||e.pitch>0x3fff)return SFSC_ERROR;
  if(!vlq(s,&t.offset,&e.duration)||!e.duration||e.duration>UINT32_MAX-t.tick)return SFSC_ERROR;
  break;
 case SFSC_CONTROLLER:e.controller=p[0];e.value=p[1];if(e.controller>127||e.value>127)return SFSC_ERROR;break;
 case SFSC_PROGRAM:e.program=p[0];if(e.program>=s->programs)return SFSC_ERROR;break;
 case SFSC_BEND:d=u16(p);e.bend=d<32768u?(int32_t)d:(int32_t)d-65536;break;
 case SFSC_TEMPO:e.tempo=u32(p);if(!e.tempo)return SFSC_ERROR;break;
 default:return SFSC_ERROR;
 }
 t.index++;
 if(t.index==s->count&&t.offset!=s->size)return SFSC_ERROR;
 *c=t;*out=e;return SFSC_EVENT;
}
int sfsc_open(struct sfsc_stream *out,const uint8_t *b,uint32_t size,uint16_t programs,uint16_t samples) {
 struct sfsc_stream s;struct sfsc_cursor c;struct sfsc_event e;int r;
 if(!out||!b||size<28||!programs||programs>128||!samples||samples>256)return SFSC_ERROR;
 if(b[0]!='S'||b[1]!='F'||b[2]!='S'||b[3]!='C'||u32(b+4)!=1||u32(b+24)!=size-28)return SFSC_ERROR;
 s.data=b;s.size=size;s.ppqn=u32(b+8);s.loop_start=u32(b+12);s.end_tick=u32(b+16);s.count=u32(b+20);s.programs=programs;s.samples=samples;
 if(!s.ppqn||s.count>100000u||s.count>(size-28)/3u||(s.loop_start!=UINT32_MAX&&s.loop_start>=s.end_tick))return SFSC_ERROR;
 sfsc_begin(&c);do{r=sfsc_next(&s,&c,&e);}while(r==SFSC_EVENT);
 if(r!=SFSC_END)return SFSC_ERROR;
 *out=s;return 0;
}
