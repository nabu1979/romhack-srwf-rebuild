#include "srwf_layer_stream.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t b[256];
static const struct sfl_region regions[2]={{0,0},{1,0}};
static void put32(uint8_t *p,uint32_t v){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static uint32_t frame(const uint8_t *body,uint32_t size,uint32_t count) {
 memset(b,0,sizeof b);memcpy(b,"SFSC",4);put32(b+4,2);put32(b+8,44100);
 put32(b+12,5);put32(b+16,100);put32(b+20,count);put32(b+24,size);
 if(size)memcpy(b+28,body,size);
 return 28+size;
}
static uint32_t fixture(void) {
 static const uint8_t body[]={
  0,0x50,0x40,0x42,0x0f,0, /* tempo */
  5,0x23,7,100,             /* controller before notes */
  0,0x33,127,               /* raw source program outside profile valid */
  0,0x43,64,0,              /* unsigned source bend */
  0,0x13,60,80,1,0,0,16,1,0,120, /* layer1, duration beyond song end */
  0,0x13,60,80,0,0,0,16,0,0,120  /* layer0, shared sample */
 };
 return frame(body,(uint32_t)sizeof body,6);
}
static int open_default(struct sfl_stream *s,uint32_t n) {
 return sfl_open(s,b,n,2,1,regions,2);
}
static void reject(uint32_t n) {
 struct sfl_stream s,before;memset(&s,0x5a,sizeof s);memcpy(&before,&s,sizeof s);
 assert(open_default(&s,n)==SFL_ERROR);assert(memcmp(&s,&before,sizeof s)==0);
}
int main(void) {
 struct sfl_stream s;struct sfl_cursor c,save;struct sfl_event e,before;
 uint32_t n=fixture(),i;
 assert(open_default(&s,n)==0);assert(s.count==6&&s.ppqn==44100&&s.loop_start==5);
 sfl_begin(&c);assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.kind==SFL_TEMPO&&e.tempo==1000000);
 assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.tick==5&&e.controller==7&&e.value==100);
 assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.program==127);
 assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.kind==SFL_BEND&&e.value==64);
 save=c;assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.region==1&&e.program==1&&e.sample==0&&e.duration==120&&e.pitch==4096);
 c=save;assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.region==1);
 assert(sfl_next(&s,&c,&e)==SFL_EVENT&&e.region==0&&e.sample==0&&e.tick==5);
 save=c;before=e;assert(sfl_next(&s,&c,&e)==SFL_END);
 assert(memcmp(&c,&save,sizeof c)==0&&memcmp(&e,&before,sizeof e)==0);
 for(i=0;i<n;i++){fixture();reject(i);}
 /* Header contract and legacy version rejection. */
 fixture();b[4]=1;reject(n);fixture();b[4]=3;reject(n);
 fixture();b[0]='?';reject(n);fixture();put32(b+8,0);reject(n);
 fixture();put32(b+16,0);put32(b+12,UINT32_MAX);reject(n);
 fixture();put32(b+12,100);reject(n);fixture();put32(b+20,100001);reject(n);
 fixture();put32(b+20,5);reject(n);fixture();put32(b+20,7);reject(n);
 fixture();b[n]=0;put32(b+24,n-27);reject(n+1);
 /* Full scan must reject a bad last note, not expose a valid prefix. */
 fixture();b[n-9]=128;reject(n); /* last key */
 fixture();b[n-8]=0;reject(n);   /* velocity */
 fixture();b[n-7]=2;reject(n);   /* program bound */
 fixture();b[n-6]=1;reject(n);   /* sample bound */
 fixture();b[n-5]=0;b[n-4]=0;reject(n); /* pitch zero */
 fixture();b[n-4]=64;reject(n); /* pitch > 0x3fff */
 fixture();b[n-3]=2;reject(n);  /* region bound */
 fixture();b[n-3]=1;reject(n);  /* region/program inconsistency */
 fixture();b[n-1]=0;reject(n);  /* duration zero */
 fixture();b[29]=0x51;reject(n);fixture();b[29]=0x60;reject(n);
 fixture();memset(b+30,0,4);reject(n); /* tempo zero */
 fixture();b[36]=128;reject(n); /* CC */
 fixture();b[37]=128;reject(n); /* CC value */
 fixture();b[40]=128;reject(n); /* source program */
 fixture();b[43]=128;reject(n); /* bend */
 fixture();b[43]=255;b[44]=255;reject(n); /* negative bend */
 /* Invalid calls and profile arrays, including unused regions. */
 fixture();assert(sfl_open(&s,b,n,0,1,regions,2)==-1);
 assert(sfl_open(&s,b,n,129,1,regions,2)==-1);
 assert(sfl_open(&s,b,n,2,0,regions,2)==-1);
 assert(sfl_open(&s,b,n,2,257,regions,2)==-1);
 assert(sfl_open(&s,b,n,2,1,regions,0)==-1);
 assert(sfl_open(&s,b,n,2,1,regions,65537)==-1);
 assert(sfl_open(&s,b,n,2,1,NULL,2)==-1);
 {static const struct sfl_region bad[]={{0,0},{1,0},{2,0}};
  assert(sfl_open(&s,b,n,2,1,bad,3)==-1);}
 /* Canonical VLQ, truncation and uint32 overflow. */
 {static const uint8_t bads[][8]={
   {0x80,0,0x30,0}, {0x90,0x80,0x80,0x80,0,0x30,0},
   {0x81,0x80,0x80,0x80,0x80,0,0x30,0}, {0x81}};
  static const uint32_t sizes[]={4,7,8,1};
  for(i=0;i<4;i++){n=frame(bads[i],sizes[i],1);reject(n);}}
 {static const uint8_t bad_duration[]={0,0x10,60,80,0,0,0,16,0,0,0x80,1};
  n=frame(bad_duration,sizeof bad_duration,1);reject(n);}
 {static const uint8_t huge_duration[]={1,0x10,60,80,0,0,0,16,0,0,0x8f,0xff,0xff,0xff,0x7f};
  n=frame(huge_duration,sizeof huge_duration,1);reject(n);}
 {static const uint8_t huge_tick[]={0x8f,0xff,0xff,0xff,0x7f,0x30,0};
  n=frame(huge_tick,sizeof huge_tick,1);put32(b+16,UINT32_MAX);put32(b+12,UINT32_MAX);
  assert(open_default(&s,n)==0);sfl_begin(&c);assert(sfl_next(&s,&c,&e)==1&&e.tick==UINT32_MAX);}
 /* Largest region ID and sample are distinct, legal full-width values. */
 {static struct sfl_region big[65536];
  static const uint8_t body[]={0,0x10,127,127,127,255,255,63,255,255,1};
  big[65535].program=127;big[65535].sample=255;n=frame(body,sizeof body,1);
  assert(sfl_open(&s,b,n,128,256,big,65536)==0);sfl_begin(&c);
  assert(sfl_next(&s,&c,&e)==1&&e.region==65535&&e.sample==255&&e.pitch==16383);}
 /* Valid empty stream; end/ppqn remain mandatory. */
 n=frame(NULL,0,0);assert(open_default(&s,n)==0);sfl_begin(&c);assert(sfl_next(&s,&c,&e)==0);
 /* next failure is transactional even if data is illegally mutated. */
 n=fixture();assert(open_default(&s,n)==0);sfl_begin(&c);save=c;
 memset(&e,0x5a,sizeof e);memcpy(&before,&e,sizeof e);b[29]=0x60;
 assert(sfl_next(&s,&c,&e)==-1&&memcmp(&c,&save,sizeof c)==0&&memcmp(&e,&before,sizeof e)==0);
 assert(sfl_next(NULL,&c,&e)==-1&&sfl_next(&s,NULL,&e)==-1&&sfl_next(&s,&c,NULL)==-1);
 puts("SFSC v2 isolated decoder tests passed");return 0;
}
