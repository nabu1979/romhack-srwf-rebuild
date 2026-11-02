/* F battle-prompt adapters, optionally with the owned native MAP display. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#include "f_bgm_binding.h"
#ifdef HOST_TEST
extern u8 memory[];
#define M(a,t) (*(volatile t *)(memory+((a)&0x1fffff)))
extern u32 native_call(u32);
#else
#define M(a,t) (*(volatile t *)(a))
static u32 native_call(u32 a) { return ((u32 (*)(void))a)(); }
#endif
struct SkipState {
 u32 phase,depth,prefix[6],accepted,bypassed,cancelled,calculations,commits;
 u32 last_gate_depth,last_gate_operand,last_commit_operand;
 u32 input_kind;
 u32 commit_depth,commit_prefix[7];
};
volatile struct SkipState f_skip;
/* Private diagnostic pause, zero in the normal probe build. */
volatile u32 f_skip_pause;
/* Original card-info state machine: 1=info wait, 3=load-directory wait.
 * Its asynchronous SIO transaction cannot tolerate the custom score's native
 * voice transactions. Physical clock, IRQ observers and tick draining continue;
 * only score progression waits. No card result, timeout or retry is rewritten. */
volatile u32 f_card_gate[2];
void f_card_music_step(void){
 u32 state=M(0x80145354,u32);f_card_gate[0]++;
 if(state==1 || state==3){f_card_gate[1]++;return;}
 ((void(*)(void))F_BGM_DISPATCH)();
}
#ifdef F_FRESH_TICKS
#include "../rebuild/fresh_ticks.h"
/* stage22's original caller holds native exclusion around this call. Four
 * tickets are its existing per-hook work budget. Keep that much scheduling
 * jitter, but never play seconds of historical notes in a catch-up burst. */
volatile u32 f_fresh_ticks[3]; /* calls, expired physical ticks, largest debt */
int f_fresh_tick_take(struct srmt_queue *q){
 u32 skipped,delta=q->posted-q->taken;
 int ready=srft_take(q,4,&skipped);
 f_fresh_ticks[0]++;
 if(delta>f_fresh_ticks[2])f_fresh_ticks[2]=delta;
 f_fresh_ticks[1]+=skipped;
 if(skipped && M(F_BGM_STATUS+0x1c,u8)){
  u32 ticks=M(F_BGM_STATUS,u32);
  M(F_BGM_STATUS+8,u32)+=735u*skipped;
  M(F_BGM_STATUS,u32)=skipped>0xffffffffu-ticks?0xffffffffu:ticks+skipped;
 }
 return ready;
}
#endif
#ifdef F_SONG_CLOCK
#include "../rebuild/song_clock.h"
volatile u32 f_song_ticks[4]; /* calls, pre-start ticks, largest debt, starts */
struct srsc_start f_song_start;
int f_song_set_bound(int bound){
 int result=((int(*)(int))F_BGM_SET_BOUND)(bound);
 srsc_bound(&f_song_start,bound,result);
 if(bound && result==0)f_song_ticks[3]++;
 return result;
}
int f_song_tick_take(struct srmt_queue *q){
 u32 skipped,delta=q->posted-q->taken;
 int ready=srsc_take(q,&f_song_start,&skipped);
 f_song_ticks[0]++;
 if(delta>f_song_ticks[2])f_song_ticks[2]=delta;
 f_song_ticks[1]+=skipped;
 if(skipped && M(F_BGM_STATUS+0x1c,u8)){
  u32 ticks=M(F_BGM_STATUS,u32);
  M(F_BGM_STATUS+8,u32)+=735u*skipped;
  M(F_BGM_STATUS,u32)=skipped>0xffffffffu-ticks?0xffffffffu:ticks+skipped;
 }
 return ready;
}
#endif
static int owner(void) {
 u32 i;
 if(M(0x80145418,u32)!=f_skip.depth) return 0;
 for(i=0;i<f_skip.depth;i++) if(M(0x801479c8+4*i,u32)!=f_skip.prefix[i]) return 0;
 return 1;
}
static int commit_owner(void) {
 u32 i;
 if(M(0x80145418,u32)!=f_skip.depth+1 || M(0x801479c8+4*f_skip.depth,u32)!=0x80011b8b)return 0;
 for(i=0;i<f_skip.depth;i++)if(M(0x801479c8+4*i,u32)!=f_skip.prefix[i])return 0;
 return 1;
}
#ifdef F_SKIP_DISPLAY
#include "f_skip_display.c"
#endif
/* Captured only at original calculation/commit boundaries. No gameplay writes. */
struct Snapshot { u32 valid,actors; u8 actor[2][16],unit[2][32],result[16]; };
volatile struct Snapshot f_skip_trace[4];
static void snapshot(u32 slot) {
 volatile struct Snapshot *s=&f_skip_trace[slot];
 u32 i,j,table=M(0x801451c4,u32),units=M(0x801451d0,u32),a,p;
 s->valid=0;s->actors=M(0x801453b0,u16);
 if(table<0x80010000 || table>0x801ff9c0 || units<0x80010000 || units>0x801fe200) return;
 for(i=0;i<2;i++) {
  a=(s->actors>>(i*8))&255;
  if(a>=100) return;
  p=table+16*a;
  for(j=0;j<16;j++)s->actor[i][j]=M(p+j,u8);
  p=units+30*M(p+2,u8);
  for(j=0;j<30;j++)s->unit[i][j]=M(p+j,u8);
  s->unit[i][30]=s->unit[i][31]=0;
 }
 for(j=0;j<16;j++)s->result[j]=M(0x80145400+j,u8);
 s->valid=1;
}
u32 f_skip_player(void) {
 u32 result;u16 held;
 /* Original defeat dialogue can use this input handler before 89/05. */
 if(f_skip.phase==3)return native_call(0x80069bc4);
 if(f_skip.phase==2) {f_skip.phase=0;f_skip.cancelled++;}
 /* Separately captured moved and stationary final-confirmation callers. */
 if(M(0x80145410,u32)!=0x80011ac3 || M(0x80145418,u32)!=1 ||
    (M(0x801479c8,u32)!=0x80010f58 && M(0x801479c8,u32)!=0x80011040) || M(0x80145498,u16)!=0) {
  f_skip.phase=0;return native_call(0x80069bc4);
 }
 held=M(0x8014564c,u16);
 if(!held) {
  f_skip.phase=1;f_skip.depth=1;f_skip.prefix[0]=M(0x801479c8,u32);f_skip.input_kind=2;
 } else if(f_skip.phase==1 && f_skip.input_kind==2 && owner() && held==0x80 && M(0x8014564a,u16)==0x80) {
  f_skip.phase=2;f_skip.accepted++;
  M(0x8014564c,u16)=0x20;result=native_call(0x80069bc4);M(0x8014564c,u16)=held;
  return result;
 } else {f_skip.phase=0;}
 return native_call(0x80069bc4);
}
u32 f_skip_enemy(void) {
 u32 i,result;u16 original;
 if(f_skip.phase==3)return native_call(0x80068ea4);
 /* Every new prompt after acceptance invalidates its unconsumed request. */
 if(f_skip.phase==2) {f_skip.phase=0;f_skip.cancelled++;}
 if(M(0x80145410,u32)!=0x80011a4e || M(0x80145418,u32)!=6 ||
    M(0x801479dc,u32)!=0x800174ad || M(0x801454a2,u8)!=11 ||
    M(0x8014a3d3,u8)!=0 || M(0x80145498,u16)!=0) {
  f_skip.phase=0;return native_call(0x80068ea4);
 }
 if(M(0x8014564c,u16)==0) {
  f_skip.phase=1;f_skip.depth=6;f_skip.input_kind=1;
  for(i=0;i<6;i++)f_skip.prefix[i]=M(0x801479c8+4*i,u32);
 } else if(f_skip.phase==1 && f_skip.input_kind==1 && owner() && M(0x8014564c,u16)==0x80 && M(0x8014564a,u16)==0x80) {
  f_skip.phase=2;f_skip.accepted++;
  original=M(0x8014564a,u16);M(0x8014564a,u16)=0x20;
  result=native_call(0x80068ea4);M(0x8014564a,u16)=original;
  return result;
 } else {f_skip.phase=0;}
 return native_call(0x80068ea4);
}
u32 f_skip_condition(void) {
 u32 result=native_call(0x800c1354);
 f_skip.last_gate_depth=M(0x80145418,u32);f_skip.last_gate_operand=M(0x80145410,u32);
 if(f_skip.phase==2 && M(0x80145410,u32)==0x80011b53 && owner()) {
#ifdef F_SKIP_DISPLAY
  if(!display_prepare()){f_skip.phase=0;return result;}
#endif
  f_skip.phase=3;f_skip.bypassed++;M(0x8014771c,u32)&=~0x100u;
 }
 return result;
}
u32 f_skip_calculation(void) {
 u32 result;
 snapshot(0);f_skip.calculations++;result=native_call(0x800940d8);snapshot(1);return result;
}
u32 f_skip_commit(void) {
 u32 result,i;
 f_skip.commit_depth=M(0x80145418,u32);
 for(i=0;i<7;i++)f_skip.commit_prefix[i]=M(0x801479c8+4*i,u32);
 snapshot(2);
 if(f_skip_pause && f_skip.phase==3 && M(0x80145410,u32)==0x80011be7 && commit_owner())return 0;
#ifdef F_SKIP_DISPLAY
 if(f_skip.phase==3){
  if(M(0x80145410,u32)!=0x80011be7 || !commit_owner())return 0;
  result=display_step();if(result==0 || result==3)return 0;
 }
#endif
 f_skip.last_commit_operand=M(0x80145410,u32);f_skip.commits++;
 if(f_skip.phase==3)f_skip.phase=0;
 result=native_call(0x800957a8);snapshot(3);return result;
}
#ifdef F_PORTRAIT_REUSE
#include "f_portrait.c"
#endif
#ifdef F_MAIN_YIELD
#include "f_main_yield.c"
#endif
#ifdef F_FASTMEM
#include "f_fastmem.c"
#endif
#ifdef F_PROLOGUE
#include "f_prologue.c"
#endif
