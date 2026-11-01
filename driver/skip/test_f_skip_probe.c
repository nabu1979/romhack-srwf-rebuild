#include <assert.h>
#include <string.h>
#define HOST_TEST
#include "f_skip_probe.c"
u8 memory[0x200000] __attribute__((aligned(4)));
static u32 calls[4], observed;
u32 native_call(u32 a) {
 if(a==0x80069bc4){calls[0]++;observed=M(0x8014564c,u16);return observed==0x20?0x5003:0x5007;}
 if(a==0x80068ea4){calls[0]++;observed=M(0x8014564a,u16);return observed==0x20?0x5002:0;}
 if(a==0x800c1354){calls[1]++;M(0x8014771c,u32)=0x12340100;return 0x6003;}
 if(a==0x800940d8){calls[2]++;return 0x6001;}
 assert(a==0x800957a8);calls[3]++;return 0x6001;
}
static void setup(void){memset(memory,0,sizeof(memory));memset((void*)&f_skip,0,sizeof(f_skip));memset(calls,0,sizeof(calls));M(0x80145410,u32)=0x80011a4e;M(0x80145418,u32)=6;M(0x801479dc,u32)=0x800174ad;M(0x801454a2,u8)=11;}
static void press(void){M(0x8014564c,u16)=0x80;M(0x8014564a,u16)=0x80;}
int main(void){
 setup();press();f_skip_enemy();assert(f_skip.accepted==0); /* held on entry */
 setup();f_skip_enemy();press();assert(f_skip_enemy()==0x5002);assert(f_skip.accepted==1&&f_skip.phase==2);assert(M(0x8014564a,u16)==0x80);assert(calls[0]==2);
 M(0x80145410,u32)=0x80011b53;assert(f_skip_condition()==0x6003);assert(f_skip.bypassed==1&&f_skip.phase==3);assert(M(0x8014771c,u32)==0x12340000);f_skip_condition();assert(f_skip.bypassed==1&&M(0x8014771c,u32)==0x12340100);
 f_skip_calculation();f_skip_commit();assert(calls[2]==1&&calls[3]==1&&f_skip.phase==0);
 setup();f_skip_enemy();press();f_skip_enemy();M(0x8014564a,u16)=0x20;M(0x8014564c,u16)=0x20;f_skip_enemy();assert(f_skip.cancelled==1&&f_skip.phase==0);M(0x80145410,u32)=0x80011b53;f_skip_condition();assert(!f_skip.bypassed);
 for(unsigned i=0;i<6;i++){setup();f_skip_enemy();press();f_skip_enemy();M(0x801479c8+i*4,u32)^=1;M(0x80145410,u32)=0x80011b53;f_skip_condition();assert(!f_skip.bypassed);}
 setup();f_skip_enemy();press();M(0x8014a3d3,u8)=1;f_skip_enemy();assert(!f_skip.accepted); /* another menu item */
 setup();f_skip_enemy();press();M(0x8014564c,u16)|=0x20;f_skip_enemy();assert(!f_skip.accepted); /* simultaneous buttons */
 setup();M(0x80145410,u32)=0x80011ac3;M(0x80145418,u32)=1;M(0x801479c8,u32)=0x80010f58;
 press();f_skip_player();assert(!f_skip.accepted);M(0x8014564c,u16)=0;f_skip_player();press();assert(f_skip_player()==0x5003);assert(f_skip.accepted==1&&M(0x8014564c,u16)==0x80);
 M(0x80145410,u32)=0x80011b53;f_skip_condition();assert(f_skip.bypassed==1);f_skip_calculation();f_skip_commit();assert(calls[2]==1&&calls[3]==1);
 /* Trace reads the two actual actor records, including different raw unit IDs. */
 setup();M(0x801451c4,u32)=0x80160000;M(0x801451d0,u32)=0x80161000;M(0x801453b0,u16)=0x0302;
 M(0x80160022,u8)=7;M(0x80160032,u8)=9;M(0x80161000+7*30+22,u16)=3500;M(0x80161000+9*30+22,u16)=5000;
 f_skip_calculation();assert(f_skip_trace[0].valid&&f_skip_trace[0].unit[0][22]==(3500&255)&&f_skip_trace[0].unit[1][22]==(5000&255));
 M(0x801453b0,u16)=0xff02;f_skip_commit();assert(!f_skip_trace[2].valid&&!f_skip_trace[3].valid);
 /* Commit has one additional original call frame, not the gate's depth. */
 setup();f_skip_enemy();M(0x80145418,u32)=7;M(0x801479e0,u32)=0x80011b8b;assert(commit_owner());
 M(0x801479e0,u32)^=1;assert(!commit_owner());
 setup();M(0x80145410,u32)=0x80011ac3;M(0x80145418,u32)=1;M(0x801479c8,u32)=0x80011040;f_skip_player();press();f_skip_player();assert(f_skip.accepted==1);
 M(0x80145410,u32)=0x80011be7;M(0x80145418,u32)=2;M(0x801479cc,u32)=0x80011b8b;f_skip.phase=3;f_skip_pause=1;assert(f_skip_commit()==0&&!calls[3]);f_skip_pause=0;f_skip_commit();assert(calls[3]==1);
 /* Lethal postlude opens a dialogue before commit. Its input must not cancel
    the already consumed skip request or reinterpret Square as Circle. */
 setup();f_skip.phase=3;M(0x80145410,u32)=0x800165e7;press();f_skip_player();assert(f_skip.phase==3&&observed==0x80);f_skip_enemy();assert(f_skip.phase==3&&observed==0x80);
 return 0;
}
