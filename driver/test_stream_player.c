#include "srwf_stream_player.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct log {uint32_t ids[24],gens[24];unsigned on,off,controls,cancels,live,max_live;int reject;};
static int on(void *v,uint32_t g,uint32_t id,const struct sfsc_event *e){struct log *l=v;unsigned i;(void)e;if(l->reject)return -1;for(i=0;i<24;i++)if(!l->ids[i])break;assert(i<24);l->ids[i]=id;l->gens[i]=g;l->on++;l->live++;if(l->live>l->max_live)l->max_live=l->live;return 0;}
static void off(void *v,uint32_t g,uint32_t id){struct log *l=v;unsigned i;for(i=0;i<24;i++)if(l->ids[i]==id&&l->gens[i]==g)break;assert(i<24);l->ids[i]=0;l->off++;l->live--;}
static int control(void *v,uint32_t g,const struct sfsc_event *e){struct log *l=v;(void)g;(void)e;l->controls++;return 0;}
static void cancel(void *v,uint32_t g){struct log *l=v;(void)g;assert(!l->live);l->cancels++;}
static void put(uint8_t *p,uint32_t x){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(x>>(8*i));}
static unsigned make(uint8_t *b,unsigned notes,uint32_t end,uint32_t loop){unsigned i,k=28;memset(b,0,1024);memcpy(b,"SFSC",4);put(b+4,1);put(b+8,1);put(b+12,loop);put(b+16,end);put(b+20,notes);for(i=0;i<notes;i++){b[k++]=0;b[k++]=0x10;b[k++]=60;b[k++]=100;b[k++]=0;b[k++]=0;b[k++]=0;b[k++]=0x10;b[k++]=20;}put(b+24,k-28);return k;}
int main(int argc,char **argv){
 uint8_t b[1024];struct sfsc_stream s;struct sfp_player p;struct log l={0};struct sfp_io io={&l,on,off,control,cancel};uint32_t g,old;unsigned n;int r;
 sfp_init(&p);n=make(b,1,10,0);assert(sfsc_open(&s,b,n,1,1)==0);assert(sfp_start(&p,&s,1,io,&g)==0);
 assert(sfp_advance(&p,g,10,100)==0&&p.loops==1&&l.live==2&&l.on==2&&l.off==0); /* crossing gate retained */
 assert(sfp_advance(&p,g,10,100)==0&&p.loops==2&&l.live==2&&l.on==3&&l.off==1);
 assert(sfp_stop(&p,g)==0&&l.on==l.off);old=g;
 n=make(b,25,30,UINT32_MAX);assert(sfsc_open(&s,b,n,1,1)==0);assert(sfp_start(&p,&s,1,io,&g)==0);assert(sfp_advance(&p,old,0,100)==SFP_STALE);assert(sfp_advance(&p,g,0,100)==SFP_FULL&&!p.running&&!l.live);
 n=make(b,1,30,UINT32_MAX);assert(sfsc_open(&s,b,n,1,1)==0);assert(sfp_start(&p,&s,1,io,&g)==0);l.reject=1;assert(sfp_advance(&p,g,0,100)==SFP_CALLBACK&&!p.running);l.reject=0;
 assert(sfp_start(&p,&s,1,io,&g)==0);assert(sfp_advance(&p,g,30,0)==SFP_MORE);assert(sfp_advance(&p,g,0,100)==0&&!p.running&&!l.live);
 assert(sfp_start(&p,&s,1,io,&g)==0);p.budget=UINT64_MAX;assert(sfp_advance(&p,g,1,100)==SFP_OVERFLOW&&!p.running);
 {
  struct sfp_player q;struct log other={0};struct sfp_io second={&other,on,off,control,cancel};uint32_t g2;unsigned frame;
  n=make(b,1,10,0);assert(sfsc_open(&s,b,n,1,1)==0);sfp_init(&q);
  assert(sfp_start(&p,&s,100000,io,&g)==0);assert(sfp_start(&q,&s,100000,second,&g2)==0);
  assert(sfp_advance(&p,g,1000000,100)==0);
  for(frame=0;frame<60;frame++)assert(sfp_advance(&q,g2,16666+(frame%3!=0),100)==0);
  assert(p.tick==q.tick&&p.budget==q.budget&&p.loops==q.loops&&p.id==q.id);
  assert(sfp_stop(&p,g)==0&&sfp_stop(&q,g2)==0);
 }
 if(argc==2){FILE *f=fopen(argv[1],"rb");long z;uint8_t *data;unsigned calls=0,first_on=0,first_control=0,loop_notes=0,loop_controls=0;struct sfsc_cursor c;struct sfsc_event e;
  assert(f&&fseek(f,0,SEEK_END)==0);z=ftell(f);assert(z>=28&&z<1000000);rewind(f);data=malloc((size_t)z);assert(data&&fread(data,1,(size_t)z,f)==(size_t)z);fclose(f);assert(sfsc_open(&s,data,(uint32_t)z,128,256)==0);
  sfsc_begin(&c);while(sfsc_next(&s,&c,&e)==1){if(e.kind==SFSC_NOTE){first_on++;if(e.tick>=s.loop_start)loop_notes++;}else{first_control++;if(e.tick>=s.loop_start)loop_controls++;}}
  memset(&l,0,sizeof l);assert(sfp_start(&p,&s,500000,io,&g)==0);
  /* One action per call makes the exact loop boundary observable. */
  while(p.loops<2){r=sfp_advance(&p,g,calls?0:UINT32_MAX,1);assert(r==SFP_MORE||r==SFP_OK);assert(++calls<100000);}
  assert(l.on==first_on+loop_notes&&l.controls==first_control+loop_controls);
  printf("two traversals: notes=%u controls=%u active carry=%u max=%u\n",l.on,l.controls,l.live,l.max_live);
  assert(l.live==2);assert(sfp_stop(&p,g)==0&&l.on==l.off);free(data);
 }
 puts("stream player tests passed");return 0;
}
