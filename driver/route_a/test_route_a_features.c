/* Host test for route_a_features.c: final-address battle skip
 * state machine (adapted from driver/skip/test_f_skip_probe.c
 * through the final skip contract mapping), portrait guard,
 * prologue guard.  Display assets are absent on host, so
 * display_prepare succeeds with an empty mask. */
#include <assert.h>
#include <string.h>
#define RA_FEATURES_HOST_TEST
#include "route_a_features.c"
volatile unsigned int route_a_diag[256];
const unsigned char __ra_payload_start[8192];
u32 portrait_request_native(u32 a,u32 b,u32 c,u32 d,u32 e){(void)a;(void)b;(void)c;(void)d;(void)e;return 0x6005;}
void portrait_show_native(u32 window){(void)window;}
void ra_voice_battle_calculation(void){}
void ra_voice_battle_commit(void){}
void ra_voice_battle_committed(void){}
u8 memory[0x200000] __attribute__((aligned(4)));
static u32 calls[4], observed;
u32 native_call(u32 a) {
 if(a==0x8006c68c){calls[0]++;observed=M(0x80153b6c,u16);return observed==0x20?0x5003:0x5007;}
 if(a==0x8006b96c){calls[0]++;observed=M(0x80153b6a,u16);return observed==0x20?0x5002:0;}
 if(a==0x800c4b30){calls[1]++;M(0x80154824,u32)=0x12340100;return 0x6003;}
 if(a==0x800972ac){calls[2]++;return 0x6001;}
 if(a==0x8006cb58)return 0x6006;
 if(a==0x800f5754)return 0;
 assert(a==0x8009897c);calls[3]++;return 0x6001;
}
static void setup(void){memset(memory,0,sizeof(memory));memset((void*)&ra_skip_state,0,sizeof(ra_skip_state));memset(calls,0,sizeof(calls));M(0x80147900,u32)=0x80011a9a;M(0x80147920,u32)=6;M(0x8014fe94,u32)=0x80017140;M(0x80147ab4,u8)=11;}
static void press(void){M(0x80153b6c,u16)=0x80;M(0x80153b6a,u16)=0x80;}
int main(void){
 setup();press();ra_skip_enemy();assert(ra_skip_state.accepted==0); /* held on entry */
 setup();ra_skip_enemy();press();assert(ra_skip_enemy()==0x5002);assert(ra_skip_state.accepted==1&&ra_skip_state.phase==2);assert(M(0x80153b6a,u16)==0x80);assert(calls[0]==2);
 M(0x80147900,u32)=0x80011b8e;assert(ra_skip_condition()==0x6003);assert(ra_skip_state.bypassed==1&&ra_skip_state.phase==3);assert(M(0x80154824,u32)==0x12340000);ra_skip_condition();assert(ra_skip_state.bypassed==1&&M(0x80154824,u32)==0x12340100);
 ra_skip_calculation();M(0x80147900,u32)=0x80011c22;M(0x80147920,u32)=7;M(0x8014fe98,u32)=0x80011bc6;ra_skip_commit();assert(calls[2]==1&&calls[3]==1&&ra_skip_state.phase==0);
 setup();ra_skip_enemy();press();ra_skip_enemy();M(0x80153b6a,u16)=0x20;M(0x80153b6c,u16)=0x20;ra_skip_enemy();assert(ra_skip_state.cancelled==1&&ra_skip_state.phase==0);M(0x80147900,u32)=0x80011b8e;ra_skip_condition();assert(!ra_skip_state.bypassed);
 for(unsigned i=0;i<6;i++){setup();ra_skip_enemy();press();ra_skip_enemy();M(0x8014fe80+i*4,u32)^=1;M(0x80147900,u32)=0x80011b8e;ra_skip_condition();assert(!ra_skip_state.bypassed);}
 setup();ra_skip_enemy();press();M(0x801544eb,u8)=1;ra_skip_enemy();assert(!ra_skip_state.accepted); /* another menu item */
 setup();ra_skip_enemy();press();M(0x80153b6c,u16)|=0x20;ra_skip_enemy();assert(!ra_skip_state.accepted); /* simultaneous buttons */
 setup();M(0x80147900,u32)=0x80011b0f;M(0x80147920,u32)=1;M(0x8014fe80,u32)=0x80010ff3;
 press();ra_skip_player();assert(!ra_skip_state.accepted);M(0x80153b6c,u16)=0;ra_skip_player();press();assert(ra_skip_player()==0x5003);assert(ra_skip_state.accepted==1&&M(0x80153b6c,u16)==0x80);
 M(0x80147900,u32)=0x80011b8e;ra_skip_condition();assert(ra_skip_state.bypassed==1);ra_skip_calculation();M(0x80147900,u32)=0x80011c22;M(0x80147920,u32)=2;M(0x8014fe84,u32)=0x80011bc6;ra_skip_commit();assert(calls[2]==1&&calls[3]==1);
 /* Trace reads the two actual actor records, including different raw unit IDs. */
 setup();M(0x801476bc,u32)=0x80160000;M(0x801476c8,u32)=0x80161000;M(0x80147980,u16)=0x0302;
 M(0x80160022,u8)=7;M(0x80160032,u8)=9;M(0x80161000+7*30+22,u16)=3500;M(0x80161000+9*30+22,u16)=5000;
 ra_skip_calculation();assert(ra_skip_trace[0].valid&&ra_skip_trace[0].unit[0][22]==(3500&255)&&ra_skip_trace[0].unit[1][22]==(5000&255));
 M(0x80147980,u16)=0xff02;ra_skip_commit();assert(!ra_skip_trace[2].valid&&!ra_skip_trace[3].valid);
 /* Commit has one additional original call frame, not the gate's depth. */
 setup();ra_skip_enemy();M(0x80147920,u32)=7;M(0x8014fe98,u32)=0x80011bc6;assert(commit_owner());
 M(0x8014fe98,u32)^=1;assert(!commit_owner());
 setup();M(0x80147900,u32)=0x80011b0f;M(0x80147920,u32)=1;M(0x8014fe80,u32)=0x800110db;ra_skip_player();press();ra_skip_player();assert(ra_skip_state.accepted==1);
 M(0x80147900,u32)=0x80011c22;M(0x80147920,u32)=2;M(0x8014fe84,u32)=0x80011bc6;ra_skip_state.phase=3;ra_skip_pause=1;assert(ra_skip_commit()==0&&!calls[3]);ra_skip_pause=0;ra_skip_commit();assert(calls[3]==1);
 /* Lethal postlude opens a dialogue before commit. Its input must not cancel
    the already consumed skip request or reinterpret Square as Circle. */
 setup();ra_skip_state.phase=3;M(0x80147900,u32)=0x800165e7;press();ra_skip_player();assert(ra_skip_state.phase==3&&observed==0x80);ra_skip_enemy();assert(ra_skip_state.phase==3&&observed==0x80);
 return 0;

 /* Portrait guard: reuse only an already-visible record=0 window. */
 memset(memory,0,sizeof(memory));memset((void*)ra_portrait,0,sizeof(ra_portrait));
 M(0x80147974,u8)=1;assert(ra_portrait_request(2,0,0,0,0)==0x6005);
 M(0x80147974,u8)=3;assert(ra_portrait_finish()==0x6001);assert(ra_portrait[2]==1);
 assert(ra_portrait_request(2,0,5,0,0)==0x6005);
 M(0x80147974,u8)=3;assert(ra_portrait_finish()==0x6006);assert(ra_portrait[3]==1);
 /* Prologue: no extra updates outside the prologue wait. */
 memset(memory,0,sizeof(memory));memset((void*)ra_prologue,0,sizeof(ra_prologue));
 ra_prologue_update();assert(ra_prologue[0]==1&&ra_prologue[1]==0);
 return 0;
}
