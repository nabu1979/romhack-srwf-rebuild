#include "rr0_bank_generations.h"
#define ALL_VOICES 0xffffffu
#define RECORDS 0x80150a90u
struct rbg_entry {
 uint32_t address,header,mask,on[24],off[24];
 uint64_t epoch[24];
 uint16_t owner[24],vab[24];
 struct rrn_clock clock;
 uint8_t pending,baseline,ready,attempted,failed;
};
static struct rbg_io rbg_io_state;
static const struct svl_context *rbg_epochs;
static struct rbg_status rbg_diagnostics;
static struct rbg_entry rbg_banks[16];
static uint32_t on_serial[24],off_serial[24];
static uint64_t off_epoch[24];
static struct {uint32_t depth,on,off,budget;int cookie;uint8_t active,bad,on_seen,off_seen,predrained;} rbg_flush_state;
static void count(uint32_t *x){if(*x!=UINT32_MAX)++*x;}
static uint16_t r16(uint32_t a){return rbg_io_state.read16(rbg_io_state.opaque,a);}
static uint32_t r32(uint32_t a){return rbg_io_state.read32(rbg_io_state.opaque,a);}
static unsigned byte(uint32_t a){return(r16(a&~1u)>>((a&1u)*8))&255u;}
static int enter(void){return rbg_io_state.enter(rbg_io_state.opaque);}
static void leave(int c){if(c==1)rbg_io_state.leave(rbg_io_state.opaque);}
static uint32_t pair(uint32_t a){uint32_t lo=r16(a);return lo|((uint32_t)r16(a+2)<<16);}
static void sync_spu(void){(void)r16(0x1f801d9cu);(void)r16(0x1f801d9eu);}
static int direct(void){return r32(0x8012cfdcu)==0x1f801c00u&&!(r32(0x8012d0a8u)&1u);}
static void fault(void){count(&rbg_diagnostics.faults);}
static void bad_mode(void){rbg_flush_state.bad=1;if(rbg_diagnostics.poison_mask||rbg_diagnostics.pending_mask)rbg_diagnostics.producer_fault=1;fault();}
static struct rrn_stamp stamp(void){struct rrn_stamp s=rbg_io_state.stamp(rbg_io_state.opaque);if(s.source!=RRN_TIMER2_CPU_MAX)s.qualified=0;return s;}
static int poll(uint32_t on,uint32_t off){
 while(rbg_flush_state.budget<RBG_POLL_LIMIT){uint32_t a,b;++rbg_flush_state.budget;count(&rbg_diagnostics.polls);sync_spu();a=pair(0x1f801d88u);b=pair(0x1f801d8cu);if(!(a&on)&&!(b&off))return 1;}return 0;
}
int rbg_bind(const struct svl_context *e,struct rbg_io x){unsigned b;
 if(rbg_diagnostics.bound||!e||!x.read16||!x.read32||!x.stamp||!x.enter||!x.leave||!x.native_close)return -1;
 rbg_io_state=x;rbg_epochs=e;for(b=0;b<16;b++)rbg_diagnostics.generation[b]=1;rbg_diagnostics.bound=1;return 0;
}
void rbg_observe_foreign(unsigned b,unsigned v){int c;if(!rbg_diagnostics.bound)return;c=enter();
 if(b>=16||v>=24){unsigned i;for(i=0;i<16;i++){rbg_diagnostics.historical_mask[i]=ALL_VOICES;if(rbg_banks[i].pending){rbg_banks[i].mask=ALL_VOICES;rbg_banks[i].baseline=rbg_banks[i].ready=0;}}rbg_diagnostics.poison_mask=65535u;fault();}
 else{rbg_diagnostics.poison_mask|=1u<<b;rbg_diagnostics.historical_mask[b]|=1u<<v;if(rbg_banks[b].pending){rbg_banks[b].mask|=1u<<v;rbg_banks[b].baseline=rbg_banks[b].ready=0;}}
 leave(c);
}
void rbg_poison_all(uint32_t mask){unsigned b;int c;if(!rbg_diagnostics.bound)return;c=enter();mask&=ALL_VOICES;if(!mask)mask=ALL_VOICES;
 for(b=0;b<16;b++){rbg_diagnostics.historical_mask[b]|=mask;if(rbg_banks[b].pending){rbg_banks[b].mask|=mask;rbg_banks[b].baseline=rbg_banks[b].ready=0;}}rbg_diagnostics.poison_mask=65535u;leave(c);
}
int rbg_poisoned(unsigned b){return b>=16||!rbg_diagnostics.bound||((rbg_diagnostics.poison_mask>>b)&1u);}
uint32_t rbg_pending(void){return rbg_diagnostics.pending_mask;}
const struct rbg_status *rbg_status(void){return &rbg_diagnostics;}
void rbg_flush_enter(void){
 if(!rbg_diagnostics.bound)return;
 if(rbg_flush_state.active){if(rbg_flush_state.depth!=UINT32_MAX)++rbg_flush_state.depth;rbg_flush_state.bad=1;rbg_diagnostics.producer_fault=1;fault();return;}
 rbg_flush_state.cookie=enter();rbg_flush_state.active=1;rbg_flush_state.depth=1;rbg_flush_state.on=rbg_flush_state.off=rbg_flush_state.budget=0;rbg_flush_state.bad=rbg_flush_state.on_seen=rbg_flush_state.off_seen=rbg_flush_state.predrained=0;
 if(rbg_diagnostics.flush_serial==UINT32_MAX){rbg_flush_state.bad=1;rbg_diagnostics.producer_fault=1;fault();}
 else if(!direct())bad_mode();else ++rbg_diagnostics.flush_serial;
}
void rbg_flush_emit(unsigned kind,uint32_t mask){
 if(!rbg_diagnostics.bound||!rbg_flush_state.active)return;
 if(!direct()){bad_mode();return;}
 if(kind>1||(kind?rbg_flush_state.on_seen:rbg_flush_state.off_seen)){rbg_flush_state.bad=1;rbg_diagnostics.producer_fault=1;fault();return;}
 mask&=ALL_VOICES;
 if(kind){rbg_flush_state.on_seen=1;rbg_flush_state.on=mask;}
 else{rbg_flush_state.off_seen=1;rbg_flush_state.off=mask;rbg_flush_state.predrained=(uint8_t)poll(mask,0);if(!rbg_flush_state.predrained)rbg_flush_state.bad=1;}
}
void rbg_flush_leave(void){unsigned v;int consumed=0,c;
 if(!rbg_diagnostics.bound||!rbg_flush_state.active)return;if(rbg_flush_state.depth>1){--rbg_flush_state.depth;return;}
 if(!direct())bad_mode();
 for(v=0;v<24;v++)if(rbg_flush_state.on&(1u<<v))on_serial[v]=rbg_diagnostics.flush_serial;
 if(!rbg_flush_state.bad&&direct()&&rbg_flush_state.off_seen&&rbg_flush_state.on_seen&&rbg_flush_state.predrained)consumed=poll(rbg_flush_state.on|rbg_flush_state.off,rbg_flush_state.off);
 if(consumed)for(v=0;v<24;v++)if(rbg_flush_state.off&(1u<<v)){off_serial[v]=rbg_diagnostics.flush_serial;off_epoch[v]=rbg_epochs->slots[v].epoch;}
 c=rbg_flush_state.cookie;rbg_flush_state.active=0;rbg_flush_state.depth=0;leave(c);
}
static int identity(unsigned b,const struct rbg_entry *e){return byte(0x801512a8u+b)==1&&r32(0x80151308u+4*b)==e->address&&r32(0x801511e8u+4*b)==e->header;}
static int guards(struct rbg_entry *e,int compare){unsigned v;uint32_t on,off;
 if(rbg_diagnostics.producer_fault||rbg_epochs->poisoned||!direct()||(r16(0x1f801daau)&0x40u))return 0;
 sync_spu();on=pair(0x80150a80u)|pair(0x1f801d88u);off=pair(0x80151188u)|pair(0x1f801d8cu);
 if((on|off)&e->mask)return 0;
 for(v=0;v<24;v++)if(e->mask&(1u<<v)){
  uint32_t r=RECORDS+54*v;uint64_t ep=rbg_epochs->slots[v].epoch;
  if(!ep||off_epoch[v]!=ep||!off_serial[v]||off_serial[v]<=on_serial[v]||byte(r+29)||r16(r)||r16(r+4)||r16(r+30)||r16(r+42))return 0;
  if(compare&&(e->epoch[v]!=ep||e->on[v]!=on_serial[v]||e->off[v]!=off_serial[v]||e->owner[v]!=r16(r+16)||e->vab[v]!=r16(r+24)))return 0;
 }
 return 1;
}
static void service(unsigned b){struct rbg_entry *e=&rbg_banks[b];unsigned v;struct rrn_stamp s;
 if(!e->pending||e->attempted||e->failed)return;e->ready=0;
 if(!identity(b,e)){e->failed=1;fault();return;}
 s=stamp();
 if(!guards(e,e->baseline)){e->baseline=0;return;}
 if(!e->baseline){
  for(v=0;v<24;v++)if(e->mask&(1u<<v)){e->epoch[v]=rbg_epochs->slots[v].epoch;e->on[v]=on_serial[v];e->off[v]=off_serial[v];e->owner[v]=r16(RECORDS+54*v+16);e->vab[v]=r16(RECORDS+54*v+24);}
  s=stamp();rrn_clock_begin(&e->clock,s);e->baseline=e->clock.valid;return;
 }
 if(rrn_clock_observe(&e->clock,s)<8||!e->clock.valid)return;
 for(v=0;v<24;v++)if((e->mask&(1u<<v))&&r16(0x1f801c0cu+16*v))return;
 e->ready=1;
}
int rbg_close_or_defer(int vab){struct rbg_entry *e;unsigned b,v;int c;
 if(!rbg_diagnostics.bound||vab<0||vab>=16)return 0;b=(unsigned)vab;c=enter();e=&rbg_banks[b];
 if(!e->pending){
  if(byte(0x801512a8u+b)!=1){leave(c);return 0;}
  e->address=r32(0x80151308u+4*b);e->header=r32(0x801511e8u+4*b);e->mask=rbg_diagnostics.historical_mask[b];
  for(v=0;v<24;v++)if(rbg_epochs->slots[v].epoch&&r16(RECORDS+54*v+24)==b)e->mask|=1u<<v;
  e->pending=1;e->baseline=e->ready=e->attempted=e->failed=0;rbg_diagnostics.pending_mask|=1u<<b;
  if(!e->address||!e->header){e->failed=1;fault();}
 }
 rbg_main_service();leave(c);return 1;
}
void rbg_tail_service(void){unsigned b;int c;if(!rbg_diagnostics.bound)return;c=enter();for(b=0;b<16;b++)service(b);leave(c);}
void rbg_main_service(void){unsigned b;int c;if(!rbg_diagnostics.bound)return;c=enter();
 for(b=0;b<16;b++){struct rbg_entry *e=&rbg_banks[b];uint16_t before;
  service(b);if(!e->pending||!e->ready||e->attempted||e->failed||r32(0x8012d010u)!=1)continue;
  if(!identity(b,e)||!guards(e,1)||!stamp().qualified){e->baseline=e->ready=0;continue;}
  before=r16(0x80151300u);if(!before){e->failed=1;fault();continue;}
  e->attempted=1;count(&rbg_diagnostics.free_calls);rbg_io_state.native_close(rbg_io_state.opaque,(int)b);
  if(byte(0x801512a8u+b)!=0||r16(0x80151300u)!=(uint16_t)(before-1)){e->failed=1;fault();continue;}
  e->pending=e->ready=e->baseline=0;rbg_diagnostics.pending_mask&=~(1u<<b);count(&rbg_diagnostics.completed);
  if(rbg_diagnostics.generation[b]==UINT32_MAX){rbg_diagnostics.poison_mask|=1u<<b;rbg_diagnostics.historical_mask[b]=ALL_VOICES;fault();}
  else{++rbg_diagnostics.generation[b];rbg_diagnostics.poison_mask&=~(1u<<b);rbg_diagnostics.historical_mask[b]=0;}
 }
 leave(c);
}
