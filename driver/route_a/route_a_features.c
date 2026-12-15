/* Route A final features (F Final / SLPS_019.24): the non-audio
 * parts of the original project, ported to the streaming
 * resident.  Battle skip (Square at the final confirmation:
 * native calculation/commit run once, result shown on the map
 * with the native MAP_EFF HP-bar/damage scripts), R1 prologue
 * fast-forward, and the dialogue portrait reuse guard.
 *
 * Battle skip/display code is driver/skip/f_skip_probe.c and
 * f_skip_display.c with every native address resolved through
 * manifests/final-skip-contract-20261105.json and
 * final-display-contract-20261105.json (the same mapping the
 * old final build generated privately; MISS descriptor order
 * is the final adaptation: foreground first, because native OT
 * insertion prepends packets).  Portrait and prologue are
 * driver/final/portrait.c and prologue.c with renamed symbols.
 * MAP script/meta assets are private payload (original disc
 * MAP_EFF.BIN and captured cache metadata, SHA-256 pinned in
 * the resident builder); without them display_prepare fails
 * and battle skip never engages.
 *
 * Diagnostics: route_a_diag[242..255] (accepted, bypassed,
 * calculations, commits, cancelled, display phase/fault/
 * prepared, portrait requests/retained/forwarded, prologue
 * callbacks/extra updates, last gate operand, display
 * mask/side, assets present).
 */
#ifndef RA_FEATURES_HOST_TEST
#include "route_a_features_config.h"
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
 if(M(0x80147920,u32)!=ra_skip_state.depth) return 0;
 for(i=0;i<ra_skip_state.depth;i++) if(M(0x8014fe80+4*i,u32)!=ra_skip_state.prefix[i]) return 0;
 return 1;
}
static int commit_owner(void) {
 u32 i;
 if(M(0x80147920,u32)!=ra_skip_state.depth+1 || M(0x8014fe80+4*ra_skip_state.depth,u32)!=0x80011bc6)return 0;
 for(i=0;i<ra_skip_state.depth;i++)if(M(0x8014fe80+4*i,u32)!=ra_skip_state.prefix[i])return 0;
 return 1;
}
#define MAP_SCRIPT ((u32)(__ra_payload_start + RA_MAP_SCRIPT_OFFSET))
#define MAP_META ((u32)(__ra_payload_start + RA_MAP_META_OFFSET))
#define POOL 0x801862e8u
#define HEADER 0x801514c8u
#define SIGNAL 0x801516ccu
#define QUEUE 0x801516d0u
#define QCOUNT 0x801518d0u
#define CALLBACK 0x80159fdcu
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
static const u32 leases[][2]={{0x80154de0,8},{0x80147954,1},{0x801479f0,4},{0x80147840,12},{0x80147900,8},{0x8015585a,6},{0x80147934,1},{0x801479b8,4},{0x80147aa0,8}
 ,{HEADER+20,8}
};
static void copy_bytes(volatile u8 *to,const volatile u8 *from,u32 n){while(n--)*to++=*from++;}
static int equal_bytes(const volatile u8 *a,const volatile u8 *b,u32 n){while(n--)if(*a++!=*b++)return 0;return 1;}
static void copy_from(volatile u8 *to,u32 from,u32 n){copy_bytes(to,(volatile u8*)from,n);}
static void copy_to(u32 to,const volatile u8 *from,u32 n){copy_bytes((volatile u8*)to,from,n);}
static u32 range(u32 p){
 if(p>=MAP_SCRIPT+0x12dc && p<MAP_SCRIPT+0x1392)return 1;
 if(p>=MAP_SCRIPT+0x1553 && p<MAP_SCRIPT+0x15f5)return 2;
 if(p>=(u32)miss_script && p<(u32)miss_script+sizeof(miss_script))return 4;
 return 0;
}
static int preflight(void){
 u32 i;
 if(M(CALLBACK,u32) || (M(HEADER,u32)&1) || M(HEADER+16,u32)!=POOL || M(HEADER+2,u16)!=64 || M(QCOUNT,u8))return 0;
 if(M(HEADER+4,u16)!=64 || M(HEADER+20,u32)!=0x801906e8 || M(HEADER+24,u32)!=0x8018fce8)return 0;
 if(M(HEADER+28,u32)!=0x8018e0e8 || M(HEADER+32,u32)!=0x8018d0e8 || M(0x801476b8,u32)!=0x8019c000 || !(M(0x80155030,u32)&0x200))return 0;
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1)return 0;
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255)return 0;
 return 1;
}
static int ra_display_prepare(void){
 u32 i,j,a,raw,flags,damage,special,primary_dead=0,table=M(0x801476bc,u32),units=M(0x801476c8,u32);
 ra_display_state.prepared=0;
#ifdef RA_FEATURES_HOST_TEST
 if(!RA_FEATURE_ASSETS){ra_display_state.mask=0;ra_display_state.phase=0;ra_display_state.prepared=1;return 1;}
#else
 if(!RA_FEATURE_ASSETS)return 0;
#endif
 if(!preflight() || table<0x80010000 || table>0x801ff9c0 || units<0x80010000 || units>0x801fe200)return 0;
 special=M(0x80147a35,u8);
 if(M(0x80147a34,u8)>=32 || (special>=32 && special<251) || special>253)return 0;
 ra_display_state.mask=0;
 for(i=0;i<2;i++){
  j=1-i;a=M(0x80147980+j,u8);if(a>=100)return 0;
  if(M(table+16*a+4,u32)&0x10000004u)return 0;
  if(((u32(*)(u32))0x80083758)(a)!=255)return 0; /* original substitute lookup */
  raw=units+30*M(table+16*a+2,u8);
  flags=M(0x80147a90+8*j,u16);damage=M(0x80147a92+8*j,u16);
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
 ((void(*)(u32,u32,u32,u32,u32,u32,u32,u32))0x80060964)(0,0x80,0,0,0,0,0xf011,root);
 return 1;
}
static void palette(u32 source,u32 dest,u32 count){
 u32 p=((u32(*)(u32,u32))0x8006130c)(source>>8,source&255);
 ((void(*)(u32,u32,u32))0x80060efc)(dest,p,count);
}
static void miss_descriptors(void){
 u32 pass,c,y,x,w,n=0,p;
 for(pass=0;pass<2;pass++)for(c=0;c<4;c++)for(y=0;y<5;y++)for(x=0;x<3;){
  if(!(miss_rows[c][y]&(4u>>x))){x++;continue;}
  w=1;while(x+w<3 && (miss_rows[c][y]&(4u>>(x+w))))w++;
  p=0x8018eaceu+14*n++;
  M(p,u16)=5;M(p+2,u16)=13;M(p+4,u8)=99;M(p+5,u8)=pass?231:230;
  M(p+6,u8)=(u8)w;M(p+7,u8)=1;
  M(p+8,u16)=(u16)(7-c*4-x-pass);M(p+10,u16)=(u16)(10-y-pass);M(p+12,u16)=1;
  x+=w;
 }
 M(0x8018eaceu+14*(n-1)+12,u16)=0;
}
static int start_side(void){
 volatile struct DisplaySide *s=&ra_display_state.sides[ra_display_state.side];
 ra_display_state.seen=0;ra_display_state.delay=0;
 M(0x80154de0,u32)=0u-s->damage;M(0x80154de4,u16)=(u16)s->actor;M(0x80154de6,u16)=0x37;
 M(0x80147934,u8)=1;M(0x801479b8,u32)=0x110230d2;M(0x80147954,u8)=0x38;M(0x801479f0,u32)=0x10d830d7;
 M(SIGNAL,u32)&=~7u;
 copy_to(0x8018eace,(volatile u8*)MAP_META,238);
 if(s->miss){miss_descriptors();palette(0x30d2,0x1102,1);ra_display_state.phase=5;return enqueue((u32)miss_script);}
 if(!s->damage){ra_display_state.phase=3;return enqueue(MAP_SCRIPT+0x12dc);}
 ra_display_state.phase=1;return enqueue(MAP_SCRIPT+0x1553);
}
/* 0=cooperative wait, 1=finished, 2=pre-lease rejection, 3=active fault. */
static u32 ra_display_step(void){
 u32 i,live=0,bits=0,r,signal;
 if(!ra_display_state.prepared)return 2;
 if(ra_display_state.phase==7){
  if(M(CALLBACK,u32) || M(QCOUNT,u8) || !equal_bytes(ra_display_state.results,(volatile u8*)0x80147a90,16)){ra_display_state.fault=7;goto fault;}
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
  copy_from(ra_display_state.results,0x80147a90,16);
  for(i=0;i<2;i++)copy_from(ra_display_state.raw[i],ra_display_state.sides[i].raw,30);
  copy_to(0x8018eace,(volatile u8*)MAP_META,238);copy_to(0x8018d1a8,(volatile u8*)(MAP_META+238),544);copy_to(0x8019e000,(volatile u8*)(MAP_META+238),512);
  for(i=0;i<64;i++)((void(*)(u32))0x80060540)(POOL+40*i);
  ((void(*)(void))0x8005c7dc)();
  ra_display_state.ticks=0;ra_display_state.side=(ra_display_state.mask&1)?0:1;
  if(!start_side())goto fault;return 0;
 }
 if(++ra_display_state.ticks>1800){ra_display_state.fault=1;goto fault;}
 if(M(CALLBACK,u32)!=0x8005d524 || M(HEADER+16,u32)!=POOL){ra_display_state.fault=2;goto fault;}
 if(!equal_bytes(ra_display_state.results,(volatile u8*)0x80147a90,16)){ra_display_state.fault=3;goto fault;}
 for(i=0;i<2;i++)if(!equal_bytes(ra_display_state.raw[i],(volatile u8*)ra_display_state.sides[i].raw,30)){ra_display_state.fault=4;goto fault;}
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1){
  r=range(M(POOL+40*i+16,u32))|range(M(POOL+40*i+20,u32));if(!r){ra_display_state.fault=5;goto fault;}bits|=r;live=1;
 }
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255){if(!range(M(QUEUE+16*i+4,u32))){ra_display_state.fault=6;goto fault;}live=1;}
 ra_display_state.seen|=bits;signal=M(SIGNAL,u32);
 if(ra_display_state.phase==1 && (ra_display_state.seen&2) && (signal&2)){palette(0x3100,0x1100,16);ra_display_state.phase=2;}
 else if(ra_display_state.phase==2){if(!enqueue(MAP_SCRIPT+0x12dc))goto fault;ra_display_state.phase=3;}
 else if(ra_display_state.phase==3 && (ra_display_state.seen&1) && (signal&1)){palette(0x30e2,0x1102,1);ra_display_state.phase=4;ra_display_state.delay=0;}
 else if(ra_display_state.phase==5 && (ra_display_state.seen&4) && (signal&1)){palette(0x30e2,0x1102,1);ra_display_state.phase=4;ra_display_state.delay=0;}
 else if(ra_display_state.phase==4 && ++ra_display_state.delay>=10 && !live && !M(QCOUNT,u8)){
  if(!ra_display_state.side && (ra_display_state.mask&2)){ra_display_state.side=1;if(!start_side())goto fault;return 0;}
  ((int(*)(int))0x8010e49cu)(0); /* DrawSync: retire the last GPU packet user. */
  copy_to(POOL,ra_display_state.pool,2560);lease_globals(1);((void(*)(void))0x8005c800)();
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
 u32 i,j,table=M(0x801476bc,u32),units=M(0x801476c8,u32),a,p;
 s->valid=0;s->actors=M(0x80147980,u16);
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
 for(j=0;j<16;j++)s->result[j]=M(0x80147a90+j,u8);
 s->valid=1;
}
u32 ra_skip_player(void) {
 u32 result;u16 held;
 /* Original defeat dialogue can use this input handler before 89/05. */
 if(ra_skip_state.phase==3)return native_call(0x8006c68c);
 if(ra_skip_state.phase==2) {ra_skip_state.phase=0;ra_skip_state.cancelled++;}
 /* Separately captured moved and stationary final-confirmation callers. */
 if(M(0x80147900,u32)!=0x80011b0f || M(0x80147920,u32)!=1 ||
    (M(0x8014fe80,u32)!=0x80010ff3 && M(0x8014fe80,u32)!=0x800110db) || M(0x801479f4,u16)!=0) {
  ra_skip_state.phase=0;return native_call(0x8006c68c);
 }
 held=M(0x80153b6c,u16);
 if(!held) {
  ra_skip_state.phase=1;ra_skip_state.depth=1;ra_skip_state.prefix[0]=M(0x8014fe80,u32);ra_skip_state.input_kind=2;
 } else if(ra_skip_state.phase==1 && ra_skip_state.input_kind==2 && owner() && held==0x80 && M(0x80153b6a,u16)==0x80) {
  ra_skip_state.phase=2;ra_skip_state.accepted++;ra_features_diag();
  M(0x80153b6c,u16)=0x20;result=native_call(0x8006c68c);M(0x80153b6c,u16)=held;
  return result;
 } else {ra_skip_state.phase=0;}
 return native_call(0x8006c68c);
}
u32 ra_skip_enemy(void) {
 u32 i,result;u16 original;
 if(ra_skip_state.phase==3)return native_call(0x8006b96c);
 /* Every new prompt after acceptance invalidates its unconsumed request. */
 if(ra_skip_state.phase==2) {ra_skip_state.phase=0;ra_skip_state.cancelled++;}
 if(M(0x80147900,u32)!=0x80011a9a || M(0x80147920,u32)!=6 ||
    M(0x8014fe94,u32)!=0x80017140 || M(0x80147ab4,u8)!=11 ||
    M(0x801544eb,u8)!=0 || M(0x801479f4,u16)!=0) {
  ra_skip_state.phase=0;return native_call(0x8006b96c);
 }
 if(M(0x80153b6c,u16)==0) {
  ra_skip_state.phase=1;ra_skip_state.depth=6;ra_skip_state.input_kind=1;
  for(i=0;i<6;i++)ra_skip_state.prefix[i]=M(0x8014fe80+4*i,u32);
 } else if(ra_skip_state.phase==1 && ra_skip_state.input_kind==1 && owner() && M(0x80153b6c,u16)==0x80 && M(0x80153b6a,u16)==0x80) {
  ra_skip_state.phase=2;ra_skip_state.accepted++;ra_features_diag();
  original=M(0x80153b6a,u16);M(0x80153b6a,u16)=0x20;
  result=native_call(0x8006b96c);M(0x80153b6a,u16)=original;
  return result;
 } else {ra_skip_state.phase=0;}
 return native_call(0x8006b96c);
}
u32 ra_skip_condition(void) {
 u32 result=native_call(0x800c4b30);
 ra_skip_state.last_gate_depth=M(0x80147920,u32);ra_skip_state.last_gate_operand=M(0x80147900,u32);
 if(ra_skip_state.phase==2 && M(0x80147900,u32)==0x80011b8e && owner()) {
  if(!ra_display_prepare()){ra_skip_state.phase=0;return result;}
  ra_skip_state.phase=3;ra_skip_state.bypassed++;M(0x80154824,u32)&=~0x100u;
 }
 return result;
}
extern void ra_voice_battle_calculation(void);
extern void ra_voice_battle_commit(void);
extern void ra_voice_battle_committed(void);
u32 ra_skip_calculation(void) {
 u32 result;
 ra_voice_battle_calculation();
 snapshot(0);ra_skip_state.calculations++;ra_features_diag();result=native_call(0x800972ac);snapshot(1);return result;
}
u32 ra_skip_commit(void) {
 u32 result,i,is_commit=M(0x80147900,u32)==0x80011c22;
 ra_skip_state.commit_depth=M(0x80147920,u32);
 for(i=0;i<7;i++)ra_skip_state.commit_prefix[i]=M(0x8014fe80+4*i,u32);
 if(is_commit)ra_voice_battle_commit();
 snapshot(2);
 if(ra_skip_pause && ra_skip_state.phase==3 && M(0x80147900,u32)==0x80011c22 && commit_owner())return 0;
 if(ra_skip_state.phase==3){
  if(M(0x80147900,u32)!=0x80011c22 || !commit_owner())return 0;
  result=ra_display_step();if(result==0 || result==3)return 0;
 }
 ra_features_diag();ra_skip_state.last_commit_operand=M(0x80147900,u32);ra_skip_state.commits++;
 if(ra_skip_state.phase==3)ra_skip_state.phase=0;
 result=native_call(0x8009897c);snapshot(3);
 if(is_commit)ra_voice_battle_committed();
 return result;
}

/* Dialogue portrait reuse guard (driver/final/portrait.c).
 * Story dialogue may request an already visible face with
 * record=0; retain its native sprites/VRAM instead of decoding
 * whatever now occupies the shared CD staging buffer. */
volatile u32 ra_portrait[4]; /* reuse window+1, requests, retained, forwarded */
#ifndef RA_FEATURES_HOST_TEST
__attribute__((naked)) u32 portrait_request_native(u32 a,u32 b,u32 c,u32 d,u32 e){
 __asm__ volatile(".set noreorder\n"
                  "addiu $sp, $sp, -56\n"
                  "sw $s0, 24($sp)\n"
                  "j 0x80076104\n"
                  "nop\n");
}
static void portrait_show_native(u32 window){((void(*)(u32))0x80072d60u)(window);}
#endif
static void ra_portrait_diag(void){
 route_a_diag[248]=ra_portrait[1];
 route_a_diag[249]=ra_portrait[2];
 route_a_diag[250]=ra_portrait[3];
}
u32 ra_portrait_request(u32 mode,u32 window,u32 record,u32 variant,u32 text){
 u32 reuse=(mode==2 && window<2 && record==0 &&
            (M(0x80147974u+window,u8)&1u));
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
  flags=M(0x80147974u+window,u8);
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
 return native_call(0x8006cb58u);
}

/* R1 prologue fast-forward (driver/final/prologue.c).  Only the
 * new-game prologue's local VM/visual time advances faster; the
 * original callback owns rendering, input sampling, task
 * removal and signals.  Hooked at its last visual update. */
volatile u32 ra_prologue[2]; /* callback visits, extra logical updates */
void ra_prologue_update(void){
 u32 budget=5,i,p;
 native_call(0x800f5754u);
 ++ra_prologue[0];
 while(budget--){
  p=M(0x801479ecu,u32);
  if(M(0x80147900u,u32)!=0x80191f9eu ||
     p<0x80000000u || p>0x801ff000u ||
     M(p,u16)!=8 || M(p+0xa28u,u32) ||
     M(p+36u,u32)!=0x8016a651u || M(p+48u,u32)!=2 ||
     ((M(0x80153b5cu,u16)&0x828u)|
      (M(0x80153b5au,u16)&0x820u))!=8u) break;
  for(i=0;i<8;i++){
   M(0x801479e0u,u32)=p+4u+i*16u;
   native_call(0x800f5c58u);
  }
  native_call(0x800f5634u);
  native_call(0x800f4fe8u);
  native_call(0x800f53d8u);
  native_call(0x800f5754u);
  ++ra_prologue[1];
 }
 route_a_diag[251]=ra_prologue[0];
 route_a_diag[252]=ra_prologue[1];
}
