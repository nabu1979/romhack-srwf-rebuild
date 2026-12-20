/* Route A features: the non-audio parts of the original
 * project, ported to the streaming resident.  Battle skip
 * (Square at the final confirmation: native calculation/commit
 * run once, result shown on the map with the native MAP_EFF
 * HP-bar/damage scripts), R1 prologue fast-forward, and the
 * dialogue portrait reuse guard.  On F also the sound-test
 * 57-item table (56 tracks + fanfare).
 *
 * Every native address and VM operand value resolves through
 * RA_FEAT_* defines (tools/route_a_targets.py FEATURE_CONSTANTS:
 * Final values are the TRIAL69 literals, F values are the old
 * F build's driver/skip/f_skip_probe.c + f_skip_display.c +
 * f_portrait.c + f_prologue.c).  The resident builder emits the
 * target's values into route_a_features_config.h; the #ifndef
 * defaults below are the Final values, which is what the host
 * test exercises.  MISS descriptor order differs per game
 * (RA_FEAT_MISS_*).
 * MAP script/meta assets are private payload (original disc
 * MAP_EFF.BIN and captured cache metadata, SHA-256 pinned in
 * the resident builder); without them display_prepare fails
 * and battle skip never engages.
 *
 * Diagnostics: route_a_diag[242..255] (accepted, bypassed,
 * calculations, commits, cancelled, display phase/fault/
 * prepared, portrait requests/retained/forwarded, prologue
 * callbacks/extra updates, last gate operand, display
 * mask/side, assets present); [504..505] sound-test table
 * entries / extra-label calls (F).
 */
#ifndef RA_FEATURES_HOST_TEST
#include "route_a_features_config.h"
#endif
#ifndef RA_FEAT_VM_OPERAND
#define RA_FEAT_VM_OPERAND 0x80147900u
#endif
#ifndef RA_FEAT_VM_DEPTH
#define RA_FEAT_VM_DEPTH 0x80147920u
#endif
#ifndef RA_FEAT_VM_STACK
#define RA_FEAT_VM_STACK 0x8014fe80u
#endif
#ifndef RA_FEAT_COMMIT_STACK_VALUE
#define RA_FEAT_COMMIT_STACK_VALUE 0x80011bc6u
#endif
#ifndef RA_FEAT_POOL
#define RA_FEAT_POOL 0x801862e8u
#endif
#ifndef RA_FEAT_HEADER
#define RA_FEAT_HEADER 0x801514c8u
#endif
#ifndef RA_FEAT_SIGNAL
#define RA_FEAT_SIGNAL 0x801516ccu
#endif
#ifndef RA_FEAT_QUEUE
#define RA_FEAT_QUEUE 0x801516d0u
#endif
#ifndef RA_FEAT_QCOUNT
#define RA_FEAT_QCOUNT 0x801518d0u
#endif
#ifndef RA_FEAT_CALLBACK
#define RA_FEAT_CALLBACK 0x80159fdcu
#endif
#ifndef RA_FEAT_CALLBACK_VALUE
#define RA_FEAT_CALLBACK_VALUE 0x8005d524u
#endif
#ifndef RA_FEAT_LEASE0
#define RA_FEAT_LEASE0 0x80154de0u
#endif
#ifndef RA_FEAT_LEASE1
#define RA_FEAT_LEASE1 0x80147954u
#endif
#ifndef RA_FEAT_LEASE2
#define RA_FEAT_LEASE2 0x801479f0u
#endif
#ifndef RA_FEAT_LEASE3
#define RA_FEAT_LEASE3 0x80147840u
#endif
#ifndef RA_FEAT_LEASE5
#define RA_FEAT_LEASE5 0x8015585au
#endif
#ifndef RA_FEAT_LEASE6
#define RA_FEAT_LEASE6 0x80147934u
#endif
#ifndef RA_FEAT_LEASE7
#define RA_FEAT_LEASE7 0x801479b8u
#endif
#ifndef RA_FEAT_LEASE8
#define RA_FEAT_LEASE8 0x80147aa0u
#endif
#ifndef RA_FEAT_SCRIPT_HP_LO
#define RA_FEAT_SCRIPT_HP_LO 0x000012dcu
#endif
#ifndef RA_FEAT_SCRIPT_HP_HI
#define RA_FEAT_SCRIPT_HP_HI 0x00001392u
#endif
#ifndef RA_FEAT_SCRIPT_DMG_LO
#define RA_FEAT_SCRIPT_DMG_LO 0x00001553u
#endif
#ifndef RA_FEAT_SCRIPT_DMG_HI
#define RA_FEAT_SCRIPT_DMG_HI 0x000015f5u
#endif
#ifndef RA_FEAT_PREFLIGHT_PTR
#define RA_FEAT_PREFLIGHT_PTR 0x801476b8u
#endif
#ifndef RA_FEAT_PREFLIGHT_FLAG
#define RA_FEAT_PREFLIGHT_FLAG 0x80155030u
#endif
#ifndef RA_FEAT_TABLE_PTR
#define RA_FEAT_TABLE_PTR 0x801476bcu
#endif
#ifndef RA_FEAT_UNITS_PTR
#define RA_FEAT_UNITS_PTR 0x801476c8u
#endif
#ifndef RA_FEAT_SPECIAL
#define RA_FEAT_SPECIAL 0x80147a35u
#endif
#ifndef RA_FEAT_SPECIAL_PRE
#define RA_FEAT_SPECIAL_PRE 0x80147a34u
#endif
#ifndef RA_FEAT_ACTORS
#define RA_FEAT_ACTORS 0x80147980u
#endif
#ifndef RA_FEAT_SUBSTITUTE_FN
#define RA_FEAT_SUBSTITUTE_FN 0x80083758u
#endif
#ifndef RA_FEAT_RESULTS
#define RA_FEAT_RESULTS 0x80147a90u
#endif
#ifndef RA_FEAT_ENQUEUE_FN
#define RA_FEAT_ENQUEUE_FN 0x80060964u
#endif
#ifndef RA_FEAT_PALETTE_LOOKUP_FN
#define RA_FEAT_PALETTE_LOOKUP_FN 0x8006130cu
#endif
#ifndef RA_FEAT_PALETTE_WRITE_FN
#define RA_FEAT_PALETTE_WRITE_FN 0x80060efcu
#endif
#ifndef RA_FEAT_MISS_C0
#define RA_FEAT_MISS_C0 0x000000e6u
#endif
#ifndef RA_FEAT_MISS_C1
#define RA_FEAT_MISS_C1 0x000000e7u
#endif
#ifndef RA_FEAT_MISS_O0
#define RA_FEAT_MISS_O0 0x00000000u
#endif
#ifndef RA_FEAT_MISS_O1
#define RA_FEAT_MISS_O1 0x00000001u
#endif
#ifndef RA_FEAT_POOL_INIT_FN
#define RA_FEAT_POOL_INIT_FN 0x80060540u
#endif
#ifndef RA_FEAT_DISPLAY_START_FN
#define RA_FEAT_DISPLAY_START_FN 0x8005c7dcu
#endif
#ifndef RA_FEAT_DRAW_SYNC_FN
#define RA_FEAT_DRAW_SYNC_FN 0x8010e49cu
#endif
#ifndef RA_FEAT_DISPLAY_END_FN
#define RA_FEAT_DISPLAY_END_FN 0x8005c800u
#endif
#ifndef RA_FEAT_PLAYER_NATIVE
#define RA_FEAT_PLAYER_NATIVE 0x8006c68cu
#endif
#ifndef RA_FEAT_PLAYER_OPERAND
#define RA_FEAT_PLAYER_OPERAND 0x80011b0fu
#endif
#ifndef RA_FEAT_PLAYER_PREFIX_MOVED
#define RA_FEAT_PLAYER_PREFIX_MOVED 0x80010ff3u
#endif
#ifndef RA_FEAT_PLAYER_PREFIX_STILL
#define RA_FEAT_PLAYER_PREFIX_STILL 0x800110dbu
#endif
#ifndef RA_FEAT_PROMPT_WORD
#define RA_FEAT_PROMPT_WORD 0x801479f4u
#endif
#ifndef RA_FEAT_PAD_HELD
#define RA_FEAT_PAD_HELD 0x80153b6cu
#endif
#ifndef RA_FEAT_PAD_EDGE
#define RA_FEAT_PAD_EDGE 0x80153b6au
#endif
#ifndef RA_FEAT_ENEMY_NATIVE
#define RA_FEAT_ENEMY_NATIVE 0x8006b96cu
#endif
#ifndef RA_FEAT_ENEMY_OPERAND
#define RA_FEAT_ENEMY_OPERAND 0x80011a9au
#endif
#ifndef RA_FEAT_ENEMY_STACK_VALUE
#define RA_FEAT_ENEMY_STACK_VALUE 0x80017140u
#endif
#ifndef RA_FEAT_ENEMY_KIND
#define RA_FEAT_ENEMY_KIND 0x80147ab4u
#endif
#ifndef RA_FEAT_ENEMY_MENU
#define RA_FEAT_ENEMY_MENU 0x801544ebu
#endif
#ifndef RA_FEAT_CONDITION_NATIVE
#define RA_FEAT_CONDITION_NATIVE 0x800c4b30u
#endif
#ifndef RA_FEAT_GATE_OPERAND
#define RA_FEAT_GATE_OPERAND 0x80011b8eu
#endif
#ifndef RA_FEAT_GATE_CLEAR_WORD
#define RA_FEAT_GATE_CLEAR_WORD 0x80154824u
#endif
#ifndef RA_FEAT_CALC_NATIVE
#define RA_FEAT_CALC_NATIVE 0x800972acu
#endif
#ifndef RA_FEAT_COMMIT_NATIVE
#define RA_FEAT_COMMIT_NATIVE 0x8009897cu
#endif
#ifndef RA_FEAT_COMMIT_OPERAND
#define RA_FEAT_COMMIT_OPERAND 0x80011c22u
#endif
#ifndef RA_FEAT_PORTRAIT_REQUEST_RESUME
#define RA_FEAT_PORTRAIT_REQUEST_RESUME 0x80076104u
#endif
#ifndef RA_FEAT_PORTRAIT_SHOW_FN
#define RA_FEAT_PORTRAIT_SHOW_FN 0x80072d60u
#endif
#ifndef RA_FEAT_PORTRAIT_FLAGS
#define RA_FEAT_PORTRAIT_FLAGS 0x80147974u
#endif
#ifndef RA_FEAT_PORTRAIT_FINISH_NATIVE
#define RA_FEAT_PORTRAIT_FINISH_NATIVE 0x8006cb58u
#endif
#ifndef RA_FEAT_PROLOGUE_NATIVE
#define RA_FEAT_PROLOGUE_NATIVE 0x800f5754u
#endif
#ifndef RA_FEAT_PROLOGUE_PTR
#define RA_FEAT_PROLOGUE_PTR 0x801479ecu
#endif
#ifndef RA_FEAT_PROLOGUE_OPERAND
#define RA_FEAT_PROLOGUE_OPERAND 0x80191f9eu
#endif
#ifndef RA_FEAT_PROLOGUE_MARKER
#define RA_FEAT_PROLOGUE_MARKER 0x8016a651u
#endif
#ifndef RA_FEAT_PROLOGUE_PAD_HELD
#define RA_FEAT_PROLOGUE_PAD_HELD 0x80153b5cu
#endif
#ifndef RA_FEAT_PROLOGUE_PAD_EDGE
#define RA_FEAT_PROLOGUE_PAD_EDGE 0x80153b5au
#endif
#ifndef RA_FEAT_PROLOGUE_SLOT_PTR
#define RA_FEAT_PROLOGUE_SLOT_PTR 0x801479e0u
#endif
#ifndef RA_FEAT_PROLOGUE_FN1
#define RA_FEAT_PROLOGUE_FN1 0x800f5c58u
#endif
#ifndef RA_FEAT_PROLOGUE_FN2
#define RA_FEAT_PROLOGUE_FN2 0x800f5634u
#endif
#ifndef RA_FEAT_PROLOGUE_FN3
#define RA_FEAT_PROLOGUE_FN3 0x800f4fe8u
#endif
#ifndef RA_FEAT_PROLOGUE_FN4
#define RA_FEAT_PROLOGUE_FN4 0x800f53d8u
#endif
#ifndef RA_MAP_SCRIPT_OFFSET
#define RA_MAP_SCRIPT_OFFSET 0
#define RA_MAP_META_OFFSET 0
#define RA_FEATURE_ASSETS 0
#else
#define RA_FEATURE_ASSETS 1
#endif
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
extern volatile unsigned int route_a_diag[];
extern const unsigned char __ra_payload_start[];
#ifdef RA_FEATURES_HOST_TEST
extern u8 memory[];
#define M(a,t) (*(volatile t *)(memory+((a)&0x1fffff)))
extern u32 native_call(u32);
extern u32 portrait_request_native(u32,u32,u32,u32,u32);
extern void portrait_show_native(u32);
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
volatile struct SkipState ra_skip_state;
volatile u32 ra_skip_pause;
static int owner(void) {
 u32 i;
 if(M(RA_FEAT_VM_DEPTH,u32)!=ra_skip_state.depth) return 0;
 for(i=0;i<ra_skip_state.depth;i++) if(M(RA_FEAT_VM_STACK+4*i,u32)!=ra_skip_state.prefix[i]) return 0;
 return 1;
}
static int commit_owner(void) {
 u32 i;
 if(M(RA_FEAT_VM_DEPTH,u32)!=ra_skip_state.depth+1 || M(RA_FEAT_VM_STACK+4*ra_skip_state.depth,u32)!=RA_FEAT_COMMIT_STACK_VALUE)return 0;
 for(i=0;i<ra_skip_state.depth;i++)if(M(RA_FEAT_VM_STACK+4*i,u32)!=ra_skip_state.prefix[i])return 0;
 return 1;
}
#define MAP_SCRIPT ((u32)(__ra_payload_start + RA_MAP_SCRIPT_OFFSET))
#define MAP_META ((u32)(__ra_payload_start + RA_MAP_META_OFFSET))
#define POOL RA_FEAT_POOL
#define HEADER RA_FEAT_HEADER
#define SIGNAL RA_FEAT_SIGNAL
#define QUEUE RA_FEAT_QUEUE
#define QCOUNT RA_FEAT_QCOUNT
#define CALLBACK RA_FEAT_CALLBACK
struct DisplaySide {u32 actor,raw,hp,damage,miss;};
/* Authored 3x5 lettering, using the existing numeric atlas's white/black runs.
 * No VRAM upload or combat calculation. Two passes give a one-pixel shadow. */
#define DESC_BYTES 644u
static const u8 miss_rows[4][5]={{5,7,7,5,5},{7,2,2,2,7},{7,4,7,1,7},{7,4,7,1,7}};
static const u8 miss_script[]={0xfb,0,1,0xbf,3,0xc0,0xb5,0xc3,45,0xf5,0x80,0xff};
struct DisplayState {
 u32 phase,ticks,seen,side,mask,delay,fault,prepared;
 struct DisplaySide sides[2];
 u8 pool[2560],meta[DESC_BYTES+1088],globals[64],results[16],raw[2][30];
};
volatile struct DisplayState ra_display_state;
/* The native MAP renderer writes POLY_FT4s here. Its original packet pools
 * overlap the menu's persistent SPRT_8s; borrowing only the actor pool leaves
 * polygon headers behind in text packets. Keep both GPU buffers resident and
 * separate until the last submitted display list has completed. */
static volatile u32 ra_display_packets[2][64*10];
static const u32 leases[][2]={{RA_FEAT_LEASE0,8},{RA_FEAT_LEASE1,1},{RA_FEAT_LEASE2,4},{RA_FEAT_LEASE3,12},{RA_FEAT_VM_OPERAND,8},{RA_FEAT_LEASE5,6},{RA_FEAT_LEASE6,1},{RA_FEAT_LEASE7,4},{RA_FEAT_LEASE8,8}
 ,{HEADER+20,8}
};
static void copy_bytes(volatile u8 *to,const volatile u8 *from,u32 n){while(n--)*to++=*from++;}
static int equal_bytes(const volatile u8 *a,const volatile u8 *b,u32 n){while(n--)if(*a++!=*b++)return 0;return 1;}
static void copy_from(volatile u8 *to,u32 from,u32 n){copy_bytes(to,(volatile u8*)from,n);}
static void copy_to(u32 to,const volatile u8 *from,u32 n){copy_bytes((volatile u8*)to,from,n);}
static u32 range(u32 p){
 if(p>=MAP_SCRIPT+RA_FEAT_SCRIPT_HP_LO && p<MAP_SCRIPT+RA_FEAT_SCRIPT_HP_HI)return 1;
 if(p>=MAP_SCRIPT+RA_FEAT_SCRIPT_DMG_LO && p<MAP_SCRIPT+RA_FEAT_SCRIPT_DMG_HI)return 2;
 if(p>=(u32)miss_script && p<(u32)miss_script+sizeof(miss_script))return 4;
 return 0;
}
static int preflight(void){
 u32 i;
 if(M(CALLBACK,u32) || (M(HEADER,u32)&1) || M(HEADER+16,u32)!=POOL || M(HEADER+2,u16)!=64 || M(QCOUNT,u8))return 0;
 if(M(HEADER+4,u16)!=64 || M(HEADER+20,u32)!=0x801906e8 || M(HEADER+24,u32)!=0x8018fce8)return 0;
 if(M(HEADER+28,u32)!=0x8018e0e8 || M(HEADER+32,u32)!=0x8018d0e8 || M(RA_FEAT_PREFLIGHT_PTR,u32)!=0x8019c000 || !(M(RA_FEAT_PREFLIGHT_FLAG,u32)&0x200))return 0;
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1)return 0;
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255)return 0;
 return 1;
}
static int ra_display_prepare(void){
 u32 i,j,a,raw,flags,damage,special,primary_dead=0,table=M(RA_FEAT_TABLE_PTR,u32),units=M(RA_FEAT_UNITS_PTR,u32);
 ra_display_state.prepared=0;
#ifdef RA_FEATURES_HOST_TEST
 if(!RA_FEATURE_ASSETS){ra_display_state.mask=0;ra_display_state.phase=0;ra_display_state.prepared=1;return 1;}
#else
 if(!RA_FEATURE_ASSETS)return 0;
#endif
 if(!preflight() || table<0x80010000 || table>0x801ff9c0 || units<0x80010000 || units>0x801fe200)return 0;
 special=M(RA_FEAT_SPECIAL,u8);
 if(M(RA_FEAT_SPECIAL_PRE,u8)>=32 || (special>=32 && special<251) || special>253)return 0;
 ra_display_state.mask=0;
 for(i=0;i<2;i++){
  j=1-i;a=M(RA_FEAT_ACTORS+j,u8);if(a>=100)return 0;
  if(M(table+16*a+4,u32)&0x10000004u)return 0;
  if(((u32(*)(u32))RA_FEAT_SUBSTITUTE_FN)(a)!=255)return 0; /* original substitute lookup */
  raw=units+30*M(table+16*a+2,u8);
  flags=M(RA_FEAT_RESULTS+8*j,u16);damage=M(RA_FEAT_RESULTS+2+8*j,u16);
  ra_display_state.sides[i].actor=a;ra_display_state.sides[i].raw=raw;
  ra_display_state.sides[i].hp=M(raw+22,u16);ra_display_state.sides[i].damage=damage;
  ra_display_state.sides[i].miss=0;
  if(i==1 && special>=251){if((flags&~0x2000u)||damage)return 0;continue;}
  if(i==1 && primary_dead)continue; /* Original commit suppresses a dead unit's counter impact. */
  if(i==0 && special==252)flags^=0x20; /* original guard result category */
  if(i==0 && special==253)flags^=0x30;
  flags&=~0x2005u;
  if(flags==2 && damage<ra_display_state.sides[i].hp)ra_display_state.mask|=1u<<i;
  else if(flags==10 && damage==ra_display_state.sides[i].hp){ra_display_state.mask|=1u<<i;if(!i)primary_dead=1;}
  else if(!flags && !damage){ra_display_state.mask|=1u<<i;ra_display_state.sides[i].miss=1;}
  else return 0;
 }
 if(ra_display_state.sides[0].raw==ra_display_state.sides[1].raw)return 0;
 ra_display_state.phase=0;ra_display_state.prepared=1;return 1;
}
static void lease_globals(int restore){
 u32 i,off=0;
 for(i=0;i<sizeof(leases)/sizeof(leases[0]);i++){
  if(restore)copy_to(leases[i][0],ra_display_state.globals+off,leases[i][1]);
  else copy_from(ra_display_state.globals+off,leases[i][0],leases[i][1]);
  off+=leases[i][1];
 }
 if(restore)M(SIGNAL,u32)=(M(SIGNAL,u32)&~7u)|ra_display_state.globals[off];
 else ra_display_state.globals[off]=(u8)(M(SIGNAL,u32)&7);
}
static int enqueue(u32 root){
 u32 i;if(M(QCOUNT,u8)>=32)return 0;
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)==255)break;
 if(i==32)return 0;
 ((void(*)(u32,u32,u32,u32,u32,u32,u32,u32))RA_FEAT_ENQUEUE_FN)(0,0x80,0,0,0,0,0xf011,root);
 return 1;
}
static void palette(u32 source,u32 dest,u32 count){
 u32 p=((u32(*)(u32,u32))RA_FEAT_PALETTE_LOOKUP_FN)(source>>8,source&255);
 ((void(*)(u32,u32,u32))RA_FEAT_PALETTE_WRITE_FN)(dest,p,count);
}
static void miss_descriptors(void){
 u32 pass,c,y,x,w,n=0,p;
 for(pass=0;pass<2;pass++)for(c=0;c<4;c++)for(y=0;y<5;y++)for(x=0;x<3;){
  if(!(miss_rows[c][y]&(4u>>x))){x++;continue;}
  w=1;while(x+w<3 && (miss_rows[c][y]&(4u>>(x+w))))w++;
  p=0x8018eaceu+14*n++;
  M(p,u16)=5;M(p+2,u16)=13;M(p+4,u8)=99;M(p+5,u8)=pass?RA_FEAT_MISS_C1:RA_FEAT_MISS_C0;
  M(p+6,u8)=(u8)w;M(p+7,u8)=1;
  M(p+8,u16)=(u16)(7-c*4-x-(pass?RA_FEAT_MISS_O1:RA_FEAT_MISS_O0));M(p+10,u16)=(u16)(10-y-(pass?RA_FEAT_MISS_O1:RA_FEAT_MISS_O0));M(p+12,u16)=1;
  x+=w;
 }
 M(0x8018eaceu+14*(n-1)+12,u16)=0;
}
static int start_side(void){
 volatile struct DisplaySide *s=&ra_display_state.sides[ra_display_state.side];
 ra_display_state.seen=0;ra_display_state.delay=0;
 M(RA_FEAT_LEASE0,u32)=0u-s->damage;M(RA_FEAT_LEASE0+4,u16)=(u16)s->actor;M(RA_FEAT_LEASE0+6,u16)=0x37;
 M(RA_FEAT_LEASE6,u8)=1;M(RA_FEAT_LEASE7,u32)=0x110230d2;M(RA_FEAT_LEASE1,u8)=0x38;M(RA_FEAT_LEASE2,u32)=0x10d830d7;
 M(SIGNAL,u32)&=~7u;
 copy_to(0x8018eace,(volatile u8*)MAP_META,238);
 if(s->miss){miss_descriptors();palette(0x30d2,0x1102,1);ra_display_state.phase=5;return enqueue((u32)miss_script);}
 if(!s->damage){ra_display_state.phase=3;return enqueue(MAP_SCRIPT+RA_FEAT_SCRIPT_HP_LO);}
 ra_display_state.phase=1;return enqueue(MAP_SCRIPT+RA_FEAT_SCRIPT_DMG_LO);
}
/* 0=cooperative wait, 1=finished, 2=pre-lease rejection, 3=active fault. */
static u32 ra_display_step(void){
 u32 i,live=0,bits=0,r,signal;
 if(!ra_display_state.prepared)return 2;
 if(ra_display_state.phase==7){
  if(M(CALLBACK,u32) || M(QCOUNT,u8) || !equal_bytes(ra_display_state.results,(volatile u8*)RA_FEAT_RESULTS,16)){ra_display_state.fault=7;goto fault;}
  for(i=0;i<2;i++)if(!equal_bytes(ra_display_state.raw[i],(volatile u8*)ra_display_state.sides[i].raw,30)){ra_display_state.fault=8;goto fault;}
  return 1;
 }
 if(ra_display_state.phase==99)return 3;
 if(!ra_display_state.phase){
  if(!ra_display_state.mask)return 1;
  if(!preflight())return 2;
  for(i=0;i<2;i++)if(M(ra_display_state.sides[i].raw+22,u16)!=ra_display_state.sides[i].hp)return 2;
  copy_from(ra_display_state.pool,POOL,2560);copy_from(ra_display_state.meta,0x8018eace,DESC_BYTES);copy_from(ra_display_state.meta+DESC_BYTES,0x8018d1a8,544);copy_from(ra_display_state.meta+DESC_BYTES+544,0x8019e000,544);lease_globals(0);
  M(HEADER+20,u32)=(u32)ra_display_packets[0];M(HEADER+24,u32)=(u32)ra_display_packets[1];
  copy_from(ra_display_state.results,RA_FEAT_RESULTS,16);
  for(i=0;i<2;i++)copy_from(ra_display_state.raw[i],ra_display_state.sides[i].raw,30);
  copy_to(0x8018eace,(volatile u8*)MAP_META,238);copy_to(0x8018d1a8,(volatile u8*)(MAP_META+238),544);copy_to(0x8019e000,(volatile u8*)(MAP_META+238),512);
  for(i=0;i<64;i++)((void(*)(u32))RA_FEAT_POOL_INIT_FN)(POOL+40*i);
  ((void(*)(void))RA_FEAT_DISPLAY_START_FN)();
  ra_display_state.ticks=0;ra_display_state.side=(ra_display_state.mask&1)?0:1;
  if(!start_side())goto fault;return 0;
 }
 if(++ra_display_state.ticks>1800){ra_display_state.fault=1;goto fault;}
 if(M(CALLBACK,u32)!=RA_FEAT_CALLBACK_VALUE || M(HEADER+16,u32)!=POOL){ra_display_state.fault=2;goto fault;}
 if(!equal_bytes(ra_display_state.results,(volatile u8*)RA_FEAT_RESULTS,16)){ra_display_state.fault=3;goto fault;}
 for(i=0;i<2;i++)if(!equal_bytes(ra_display_state.raw[i],(volatile u8*)ra_display_state.sides[i].raw,30)){ra_display_state.fault=4;goto fault;}
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1){
  r=range(M(POOL+40*i+16,u32))|range(M(POOL+40*i+20,u32));if(!r){ra_display_state.fault=5;goto fault;}bits|=r;live=1;
 }
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255){if(!range(M(QUEUE+16*i+4,u32))){ra_display_state.fault=6;goto fault;}live=1;}
 ra_display_state.seen|=bits;signal=M(SIGNAL,u32);
 if(ra_display_state.phase==1 && (ra_display_state.seen&2) && (signal&2)){palette(0x3100,0x1100,16);ra_display_state.phase=2;}
 else if(ra_display_state.phase==2){if(!enqueue(MAP_SCRIPT+RA_FEAT_SCRIPT_HP_LO))goto fault;ra_display_state.phase=3;}
 else if(ra_display_state.phase==3 && (ra_display_state.seen&1) && (signal&1)){palette(0x30e2,0x1102,1);ra_display_state.phase=4;ra_display_state.delay=0;}
 else if(ra_display_state.phase==5 && (ra_display_state.seen&4) && (signal&1)){palette(0x30e2,0x1102,1);ra_display_state.phase=4;ra_display_state.delay=0;}
 else if(ra_display_state.phase==4 && ++ra_display_state.delay>=10 && !live && !M(QCOUNT,u8)){
  if(!ra_display_state.side && (ra_display_state.mask&2)){ra_display_state.side=1;if(!start_side())goto fault;return 0;}
  ((int(*)(int))RA_FEAT_DRAW_SYNC_FN)(0); /* DrawSync: retire the last GPU packet user. */
  copy_to(POOL,ra_display_state.pool,2560);lease_globals(1);((void(*)(void))RA_FEAT_DISPLAY_END_FN)();
  copy_to(0x8018eace,ra_display_state.meta,DESC_BYTES);copy_to(0x8018d1a8,ra_display_state.meta+DESC_BYTES,544);copy_to(0x8019e000,ra_display_state.meta+DESC_BYTES+544,544);ra_display_state.phase=7;
 }
 return 0;
fault:ra_display_state.phase=99;return 3;
}

static void ra_features_diag(void){
 route_a_diag[242]=ra_skip_state.accepted;
 route_a_diag[243]=ra_skip_state.bypassed;
 route_a_diag[244]=ra_skip_state.calculations;
 route_a_diag[245]=ra_skip_state.commits;
 route_a_diag[246]=ra_skip_state.cancelled;
 route_a_diag[253]=ra_skip_state.last_gate_operand;
 route_a_diag[255]=RA_FEATURE_ASSETS;
 route_a_diag[247]=ra_display_state.phase|(ra_display_state.fault<<8)|(ra_display_state.prepared<<16);
 route_a_diag[254]=ra_display_state.mask|(ra_display_state.side<<8);
}
/* Captured only at original calculation/commit boundaries. No gameplay writes. */
struct Snapshot { u32 valid,actors; u8 actor[2][16],unit[2][32],result[16]; };
volatile struct Snapshot ra_skip_trace[4];
static void snapshot(u32 slot) {
 volatile struct Snapshot *s=&ra_skip_trace[slot];
 u32 i,j,table=M(RA_FEAT_TABLE_PTR,u32),units=M(RA_FEAT_UNITS_PTR,u32),a,p;
 s->valid=0;s->actors=M(RA_FEAT_ACTORS,u16);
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
 for(j=0;j<16;j++)s->result[j]=M(RA_FEAT_RESULTS+j,u8);
 s->valid=1;
}
u32 ra_skip_player(void) {
 u32 result;u16 held;
 /* Original defeat dialogue can use this input handler before 89/05. */
 if(ra_skip_state.phase==3)return native_call(RA_FEAT_PLAYER_NATIVE);
 if(ra_skip_state.phase==2) {ra_skip_state.phase=0;ra_skip_state.cancelled++;}
 /* Separately captured moved and stationary final-confirmation callers. */
 if(M(RA_FEAT_VM_OPERAND,u32)!=RA_FEAT_PLAYER_OPERAND || M(RA_FEAT_VM_DEPTH,u32)!=1 ||
    (M(RA_FEAT_VM_STACK,u32)!=RA_FEAT_PLAYER_PREFIX_MOVED && M(RA_FEAT_VM_STACK,u32)!=RA_FEAT_PLAYER_PREFIX_STILL) || M(RA_FEAT_PROMPT_WORD,u16)!=0) {
  ra_skip_state.phase=0;return native_call(RA_FEAT_PLAYER_NATIVE);
 }
 held=M(RA_FEAT_PAD_HELD,u16);
 if(!held) {
  ra_skip_state.phase=1;ra_skip_state.depth=1;ra_skip_state.prefix[0]=M(RA_FEAT_VM_STACK,u32);ra_skip_state.input_kind=2;
 } else if(ra_skip_state.phase==1 && ra_skip_state.input_kind==2 && owner() && held==0x80 && M(RA_FEAT_PAD_EDGE,u16)==0x80) {
  ra_skip_state.phase=2;ra_skip_state.accepted++;ra_features_diag();
  M(RA_FEAT_PAD_HELD,u16)=0x20;result=native_call(RA_FEAT_PLAYER_NATIVE);M(RA_FEAT_PAD_HELD,u16)=held;
  return result;
 } else {ra_skip_state.phase=0;}
 return native_call(RA_FEAT_PLAYER_NATIVE);
}
u32 ra_skip_enemy(void) {
 u32 i,result;u16 original;
 if(ra_skip_state.phase==3)return native_call(RA_FEAT_ENEMY_NATIVE);
 /* Every new prompt after acceptance invalidates its unconsumed request. */
 if(ra_skip_state.phase==2) {ra_skip_state.phase=0;ra_skip_state.cancelled++;}
 if(M(RA_FEAT_VM_OPERAND,u32)!=RA_FEAT_ENEMY_OPERAND || M(RA_FEAT_VM_DEPTH,u32)!=6 ||
    M(RA_FEAT_VM_STACK+20,u32)!=RA_FEAT_ENEMY_STACK_VALUE || M(RA_FEAT_ENEMY_KIND,u8)!=11 ||
    M(RA_FEAT_ENEMY_MENU,u8)!=0 || M(RA_FEAT_PROMPT_WORD,u16)!=0) {
  ra_skip_state.phase=0;return native_call(RA_FEAT_ENEMY_NATIVE);
 }
 if(M(RA_FEAT_PAD_HELD,u16)==0) {
  ra_skip_state.phase=1;ra_skip_state.depth=6;ra_skip_state.input_kind=1;
  for(i=0;i<6;i++)ra_skip_state.prefix[i]=M(RA_FEAT_VM_STACK+4*i,u32);
 } else if(ra_skip_state.phase==1 && ra_skip_state.input_kind==1 && owner() && M(RA_FEAT_PAD_HELD,u16)==0x80 && M(RA_FEAT_PAD_EDGE,u16)==0x80) {
  ra_skip_state.phase=2;ra_skip_state.accepted++;ra_features_diag();
  original=M(RA_FEAT_PAD_EDGE,u16);M(RA_FEAT_PAD_EDGE,u16)=0x20;
  result=native_call(RA_FEAT_ENEMY_NATIVE);M(RA_FEAT_PAD_EDGE,u16)=original;
  return result;
 } else {ra_skip_state.phase=0;}
 return native_call(RA_FEAT_ENEMY_NATIVE);
}
u32 ra_skip_condition(void) {
 u32 result=native_call(RA_FEAT_CONDITION_NATIVE);
 ra_skip_state.last_gate_depth=M(RA_FEAT_VM_DEPTH,u32);ra_skip_state.last_gate_operand=M(RA_FEAT_VM_OPERAND,u32);
 if(ra_skip_state.phase==2 && M(RA_FEAT_VM_OPERAND,u32)==RA_FEAT_GATE_OPERAND && owner()) {
  if(!ra_display_prepare()){ra_skip_state.phase=0;return result;}
  ra_skip_state.phase=3;ra_skip_state.bypassed++;M(RA_FEAT_GATE_CLEAR_WORD,u32)&=~0x100u;
 }
 return result;
}
extern void ra_voice_battle_calculation(void);
extern void ra_voice_battle_commit(void);
extern void ra_voice_battle_committed(void);
u32 ra_skip_calculation(void) {
 u32 result;
 ra_voice_battle_calculation();
 snapshot(0);ra_skip_state.calculations++;ra_features_diag();result=native_call(RA_FEAT_CALC_NATIVE);snapshot(1);return result;
}
u32 ra_skip_commit(void) {
 u32 result,i,is_commit=M(RA_FEAT_VM_OPERAND,u32)==RA_FEAT_COMMIT_OPERAND;
 ra_skip_state.commit_depth=M(RA_FEAT_VM_DEPTH,u32);
 for(i=0;i<7;i++)ra_skip_state.commit_prefix[i]=M(RA_FEAT_VM_STACK+4*i,u32);
 if(is_commit)ra_voice_battle_commit();
 snapshot(2);
 if(ra_skip_pause && ra_skip_state.phase==3 && M(RA_FEAT_VM_OPERAND,u32)==RA_FEAT_COMMIT_OPERAND && commit_owner())return 0;
 if(ra_skip_state.phase==3){
  if(M(RA_FEAT_VM_OPERAND,u32)!=RA_FEAT_COMMIT_OPERAND || !commit_owner())return 0;
  result=ra_display_step();if(result==0 || result==3)return 0;
 }
 ra_features_diag();ra_skip_state.last_commit_operand=M(RA_FEAT_VM_OPERAND,u32);ra_skip_state.commits++;
 if(ra_skip_state.phase==3)ra_skip_state.phase=0;
 result=native_call(RA_FEAT_COMMIT_NATIVE);snapshot(3);
 if(is_commit)ra_voice_battle_committed();
 return result;
}

/* Dialogue portrait reuse guard (driver/final/portrait.c,
 * driver/skip/f_portrait.c).
 * Story dialogue may request an already visible face with
 * record=0; retain its native sprites/VRAM instead of decoding
 * whatever now occupies the shared CD staging buffer. */
volatile u32 ra_portrait[4]; /* reuse window+1, requests, retained, forwarded */
#ifndef RA_FEATURES_HOST_TEST
__attribute__((naked)) u32 portrait_request_native(u32 a,u32 b,u32 c,u32 d,u32 e){
 __asm__ volatile(".set noreorder\n"
                  "addiu $sp, $sp, -56\n"
                  "sw $s0, 24($sp)\n"
                  "j %0\n"
                  "nop\n" :: "i"(RA_FEAT_PORTRAIT_REQUEST_RESUME));
}
static void portrait_show_native(u32 window){((void(*)(u32))RA_FEAT_PORTRAIT_SHOW_FN)(window);}
#endif
static void ra_portrait_diag(void){
 route_a_diag[248]=ra_portrait[1];
 route_a_diag[249]=ra_portrait[2];
 route_a_diag[250]=ra_portrait[3];
}
u32 ra_portrait_request(u32 mode,u32 window,u32 record,u32 variant,u32 text){
 u32 reuse=(mode==2 && window<2 && record==0 &&
            (M(RA_FEAT_PORTRAIT_FLAGS+window,u8)&1u));
 u32 result;
 ra_portrait[0]=0;ra_portrait[1]++;
 result=portrait_request_native(mode,window,record,variant,text);
 if(reuse)ra_portrait[0]=window+1;
 ra_portrait_diag();
 return result;
}
u32 ra_portrait_finish(void){
 u32 window,flags=0,receipt=ra_portrait[0];
 ra_portrait[0]=0;
 for(window=0;window<2;window++){
  flags=M(RA_FEAT_PORTRAIT_FLAGS+window,u8);
  if(flags&2u)break;
 }
 if(window<2 && receipt==window+1 && (flags&7u)==3u){
  ra_portrait[2]++;
  if(flags&0x20u)portrait_show_native(window+4);
  ra_portrait_diag();
  return 0x6001u;
 }
 ra_portrait[3]++;
 ra_portrait_diag();
 return native_call(RA_FEAT_PORTRAIT_FINISH_NATIVE);
}

/* R1 prologue fast-forward (driver/final/prologue.c,
 * driver/skip/f_prologue.c).  Only the
 * new-game prologue's local VM/visual time advances faster; the
 * original callback owns rendering, input sampling, task
 * removal and signals.  Hooked at its last visual update. */
volatile u32 ra_prologue[2]; /* callback visits, extra logical updates */
void ra_prologue_update(void){
 u32 budget=5,i,p;
 native_call(RA_FEAT_PROLOGUE_NATIVE);
 ++ra_prologue[0];
 while(budget--){
  p=M(RA_FEAT_PROLOGUE_PTR,u32);
  if(M(RA_FEAT_VM_OPERAND,u32)!=RA_FEAT_PROLOGUE_OPERAND ||
     p<0x80000000u || p>0x801ff000u ||
     M(p,u16)!=8 || M(p+0xa28u,u32) ||
     M(p+36u,u32)!=RA_FEAT_PROLOGUE_MARKER || M(p+48u,u32)!=2 ||
     ((M(RA_FEAT_PROLOGUE_PAD_HELD,u16)&0x828u)|
      (M(RA_FEAT_PROLOGUE_PAD_EDGE,u16)&0x820u))!=8u) break;
  for(i=0;i<8;i++){
   M(RA_FEAT_PROLOGUE_SLOT_PTR,u32)=p+4u+i*16u;
   native_call(RA_FEAT_PROLOGUE_FN1);
  }
  native_call(RA_FEAT_PROLOGUE_FN2);
  native_call(RA_FEAT_PROLOGUE_FN3);
  native_call(RA_FEAT_PROLOGUE_FN4);
  native_call(RA_FEAT_PROLOGUE_NATIVE);
  ++ra_prologue[1];
 }
 route_a_diag[251]=ra_prologue[0];
 route_a_diag[252]=ra_prologue[1];
}

#ifdef RA_SOUNDSELECT57
/* F sound-test 57 items: resident copy of the native 53-entry
 * cue/label table (0x8012ca74) extended with cues 37/48/61
 * (archives 33/44/67, converted tracks the native menu lacks)
 * and cue 78 (archive 68, title fanfare; native playback by
 * specification -- it plays before the card load, so no SS
 * selection is ever in effect for it).  Unconverted archives
 * 55/56/57 stay hidden.  This is the old F build's final
 * 57-item form; the boot patches point the three native table
 * loads and the label call here (tools/route_a_targets.py).
 * Selection maintenance (options round trip) is the generic
 * resident mechanism in route_a_resident.c. */
#define RA_SS_TABLE_SRC 0x8012ca74u
#define RA_SS_LABEL_NATIVE 0x8006805cu
volatile u8 ra_soundselect_table[122] __attribute__((aligned(4)));
static const u8 ra_ss_extra_labels[7][4] = {
 {'0','3','3',0xff},{'0','4','4',0xff},{'0','5','5',0xff},
 {'0','5','6',0xff},{'0','5','7',0xff},{'0','6','7',0xff},
 {'0','6','8',0xff}};
void ra_soundselect_init(void){
 static const u8 extra[8]={37,240,48,241,61,245,78,246};
 u32 i;
 for(i=0;i<106;i++)
  ra_soundselect_table[i]=M(RA_SS_TABLE_SRC+i,u8);
 for(i=0;i<8;i++)ra_soundselect_table[106+i]=extra[i];
 ra_soundselect_table[114]=0xff;ra_soundselect_table[115]=0xff;
 route_a_diag[504]=57;
}
const u8 *ra_soundselect_label(const u8 *base,u32 label){
 if(label>=240 && label<247){
  route_a_diag[505]++;
  return ra_ss_extra_labels[label-240];
 }
 return ((const u8 *(*)(const u8 *,u32))RA_SS_LABEL_NATIVE)
  (base,label);
}
#endif
