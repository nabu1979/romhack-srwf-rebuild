#include "srwf_layer_clock.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct logrow { char kind;uint32_t generation,id;unsigned region; };
struct log {struct logrow rows[512];unsigned n;int fail_on,fail_control,drop;};
static void add(struct log*l,char k,uint32_t g,uint32_t id,unsigned r){assert(l->n<512);l->rows[l->n++]=(struct logrow){k,g,id,r};}
static int on(void*x,uint32_t g,uint32_t id,const struct sfl_event*e){struct log*l=x;add(l,'n',g,id,e->region);return l->fail_on?-1:l->drop;}
static void off(void*x,uint32_t g,uint32_t id){add(x,'o',g,id,0);}
static int control(void*x,uint32_t g,const struct sfl_event*e){struct log*l=x;add(l,'c',g,0,e->controller);return l->fail_control;}
static void cancel(void*x,uint32_t g){add(x,'x',g,0,0);}
static struct slc_io io(struct log*l){struct slc_io r={l,on,off,control,cancel};return r;}
static const struct sfl_region regions[]={{0,0},{1,0}};
static void put32(uint8_t*b,uint32_t x){unsigned i;for(i=0;i<4;i++)b[i]=(uint8_t)(x>>(8*i));}
static unsigned frame(uint8_t*b,unsigned region,unsigned duration,int cc,unsigned count){
 unsigned i,n=28;memset(b,0,512);memcpy(b,"SFSC",4);put32(b+4,2);put32(b+8,480);put32(b+12,2);put32(b+16,4);
 for(i=0;i<count;i++){
  b[n++]=(uint8_t)(i?0:2);b[n++]=0x10;b[n++]=60;b[n++]=100;b[n++]=(uint8_t)region;b[n++]=0;
  b[n++]=0;b[n++]=16;b[n++]=(uint8_t)region;b[n++]=0;b[n++]=(uint8_t)duration;
 }
 if(cc){b[n++]=0;b[n++]=0x20;b[n++]=7;b[n++]=80;}
 put32(b+20,count+(unsigned)cc);put32(b+24,n-28);return n;
}
static struct sfl_stream stream(uint8_t*b,unsigned region,unsigned duration,int cc,unsigned count){
 struct sfl_stream s;unsigned n=frame(b,region,duration,cc,count);assert(!sfl_open(&s,b,n,2,1,regions,2));return s;
}
static struct srwf_source_tempo tempo(void){
 static const struct srwf_source_tempo_segment seg[]={{100,480000}};
 struct srwf_source_tempo t;assert(!srwf_source_tempo_init(&t,seg,1,480,0,0,100*256));return t;
}
int main(void){
 uint8_t a[512],b[512];struct sfl_stream first,steady;struct srwf_source_tempo t;struct slc_player p,before;
 struct log l={0};uint32_t g=99;unsigned n;
 first=stream(a,0,3,1,1);steady=stream(b,1,3,0,1);t=tempo();slc_init(&p);
 assert(slc_start(&p,&first,&steady,&t,512,100,io(&l),&g)==SLC_OK&&g==1);
 before=p;assert(slc_step(&p,2,20,0)==SLC_STALE&&memcmp(&p,&before,sizeof p)==0&&!l.n);
 assert(slc_step(&p,g,20,1)==SLC_OK&&memcmp(&p,&before,sizeof p)==0);
 assert(slc_step(&p,g,20,0)==SLC_OK);assert(l.n==2&&l.rows[0].region==0&&l.rows[0].id==101&&l.rows[1].kind=='c');
 assert(p.gates[0].remaining_q8==768&&p.remaining_q8==512);
 assert(slc_step(&p,g,20,0)==SLC_OK);assert(p.loops==1&&l.n==3&&l.rows[2].region==1&&l.rows[2].id==102);
 assert(slc_step(&p,g,20,0)==SLC_OK);assert(l.rows[3].kind=='o'&&l.rows[3].id==101&&l.rows[4].region==1);
 /* Intro CC at same source tick never appears in steady stream. */
 for(n=2;n<l.n;n++)assert(l.rows[n].kind!='c');
 before=p;{uint32_t untouched=123;struct sfl_stream bad=first;bad.count=0; /* open revalidates actual data, not forged count */
  (void)bad;put32(a+12,UINT32_MAX);assert(slc_start(&p,&first,&steady,&t,512,p.id,io(&l),&untouched)==SLC_INVALID);
  assert(memcmp(&p,&before,sizeof p)==0&&untouched==123);put32(a+12,2);}
 assert(slc_stop(&p,77)==SLC_STALE);assert(slc_stop(&p,g)==SLC_OK&&l.rows[l.n-1].kind=='x');
 n=l.n;assert(slc_stop(&p,g)==SLC_OK&&l.n==n);
 assert(slc_start(&p,&first,&steady,&t,512,0,io(&l),&g)==SLC_INVALID); /* no note ID reuse */
 assert(slc_start(&p,&first,&steady,&t,512,p.id,io(&l),&g)==SLC_OK&&g==2);
 assert(slc_step(&p,1,20,0)==SLC_STALE&&l.n==n);
 assert(slc_stop(&p,g)==SLC_OK);
 /* Overshoot and overdue newly-created gates wait until following scan. */
 memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,1,0,1);steady=stream(b,1,1,0,1);
 assert(!slc_start(&p,&first,&steady,&t,1,0,io(&l),&g));assert(!slc_step(&p,g,20,0));
 assert(l.n==1&&p.gates[0].remaining_q8==-255&&p.remaining_q8==1);
 assert(!slc_step(&p,g,20,0));assert(l.rows[1].kind=='o'&&l.rows[2].kind=='n');
 assert(!slc_stop(&p,g));
 /* Existing gates use OLD 512; notes use NEW 1024 at a tempo transition. */
 {static const struct srwf_source_tempo_segment seg[]={{0,480000},{10,240000}};
  assert(!srwf_source_tempo_init(&t,seg,2,480,1,0,512));}
 memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,4,0,1);steady=stream(b,1,4,0,1);
 assert(!slc_start(&p,&first,&steady,&t,512,0,io(&l),&g));assert(!slc_step(&p,g,20,0));
 assert(p.tempo.current_index==0&&p.gates[0].remaining_q8==1024);
 assert(!slc_step(&p,g,20,0));assert(p.tempo.current_index==1&&p.gates[0].remaining_q8==512);
 assert(!slc_stop(&p,g));
 /* Callbacks and capacity/budget fail only current generation via cancel. */
 t=tempo();memset(&l,0,sizeof l);slc_init(&p);l.fail_on=1;
 assert(!slc_start(&p,&first,&steady,&t,512,0,io(&l),&g));assert(slc_step(&p,g,20,0)==SLC_CALLBACK);
 assert(!p.running&&l.n==2&&l.rows[1].kind=='x'&&l.rows[1].generation==g);
 memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,100,0,33);
 assert(!slc_start(&p,&first,&steady,&t,512,0,io(&l),&g));assert(slc_step(&p,g,100,0)==SLC_CAPACITY);
 assert(l.n==33&&l.rows[32].kind=='x'&&!p.running);
 memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,3,1,1);
 assert(!slc_start(&p,&first,&steady,&t,512,0,io(&l),&g));assert(slc_step(&p,g,1,0)==SLC_BUDGET);
 assert(l.n==2&&l.rows[1].kind=='x');
 /* Drop is not a fatal callback; off remains harmless backend contract. */
 memset(&l,0,sizeof l);slc_init(&p);l.drop=1;
 assert(!slc_start(&p,&first,&steady,&t,512,0,io(&l),&g));assert(!slc_step(&p,g,20,0)&&p.running);
 /* Group metadata derives identity, never same-tick heuristic. 33 layer events
  * arranged as 32+1 consume two logical timers rather than 33. */
 {uint8_t groups[33]={32},sg[1]={1};unsigned active=0;groups[32]=1;
  memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,100,0,33);steady=stream(b,1,100,0,1);
  assert(!slc_start_grouped(&p,&first,&steady,groups,33,sg,1,&t,512,0,io(&l),&g));
  assert(!slc_step(&p,g,100,0));
  for(n=0;n<SLC_GATES;n++)active+=p.gates[n].active;
  assert(active==2&&p.gates[0].layers==32&&p.gates[1].layers==1&&l.n==33);
  before=p;groups[0]=33;
  assert(slc_start_grouped(&p,&first,&steady,groups,33,sg,1,&t,512,p.id,io(&l),&g)==SLC_INVALID);
  assert(memcmp(&p,&before,sizeof p)==0);groups[0]=32;
  assert(!slc_stop(&p,g));
 }
 /* Nonloop end drains gates. Same owner/ch/key off affects later same-key
  * owned IDs but does not prematurely free their source timer. No cancel at end. */
 {uint8_t groups[2]={1,1};unsigned prior;
  memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,1,0,2);
  a[49]=3;put32(a+12,UINT32_MAX);put32(a+16,2);
  assert(!sfl_open(&first,a,50,2,1,regions,2));
  assert(!slc_start_grouped(&p,&first,0,groups,2,0,0,&t,512,0,io(&l),&g));
  assert(!slc_step(&p,g,100,0)&&p.ended&&p.running&&l.n==2);
  assert(!slc_step(&p,g,100,0)&&p.running&&l.n==4);
  assert(l.rows[2].kind=='o'&&l.rows[2].id==1&&l.rows[3].kind=='o'&&l.rows[3].id==2);
  assert(p.gates[1].active&&p.gates[1].released);prior=p.tempo.remaining_q8;
  assert(!slc_step(&p,g,100,0)&&!p.running&&l.n==4);
  assert(p.tempo.remaining_q8==prior); /* final gate scan stops before tempo */
  assert(!slc_stop(&p,g)&&l.n==5&&l.rows[4].kind=='x');
  assert(!slc_stop(&p,g)&&l.n==5);
 }
 /* Silent source note creates no voice/ID, but its key-off can release an
  * existing owned same-key voice and its timer participates in end drain. */
 {uint8_t groups[1]={1};struct slc_silent silent={1,2,1,0,60};
  memset(&l,0,sizeof l);slc_init(&p);first=stream(a,0,4,0,1);
  put32(a+12,UINT32_MAX);put32(a+16,2);assert(!sfl_open(&first,a,39,2,1,regions,2));
  assert(!slc_start_source(&p,&first,0,groups,1,0,0,&silent,1,0,0,&t,512,0,io(&l),&g));
  assert(!slc_step(&p,g,100,0)&&l.n==1&&p.id==1&&p.ended&&p.running);
  assert(!slc_step(&p,g,100,0)&&l.n==2&&l.rows[1].kind=='o'&&l.rows[1].id==1&&p.running);
  assert(!slc_step(&p,g,100,0)&&!p.running&&l.n==2);
  assert(!slc_stop(&p,g)&&l.n==3&&l.rows[2].kind=='x');
  silent.before_event_index=0;silent.tick=3;before=p;
  assert(slc_start_source(&p,&first,0,groups,1,0,0,&silent,1,0,0,&t,512,p.id,io(&l),&g)==SLC_INVALID);
  assert(memcmp(&p,&before,sizeof p)==0);
 }
 puts("layer clock tests passed");return 0;
}
