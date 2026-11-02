/* Included by the fixed-state probe only with F_SKIP_DISPLAY.
 * Original private MAP scripts/metadata are supplied by the checked builder.
 * This controller never writes combat results or raw unit records. */
#ifndef MAP_SCRIPT
#define MAP_SCRIPT 0x80704000u
#endif
#ifndef MAP_META
#define MAP_META 0x80709000u
#endif
#define POOL 0x801862e8u
#define HEADER 0x801468f0u
#define SIGNAL 0x80146af4u
#define QUEUE 0x80146af8u
#define QCOUNT 0x80146cf8u
#define CALLBACK 0x80147844u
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
volatile struct DisplayState f_display;
#ifdef F_DISPLAY_PACKETS
/* The native MAP renderer writes POLY_FT4s here. Its original packet pools
 * overlap the menu's persistent SPRT_8s; borrowing only the actor pool leaves
 * polygon headers behind in text packets. Keep both GPU buffers resident and
 * separate until the last submitted display list has completed. */
static volatile u32 f_display_packets[2][64*10];
#endif
static const u32 leases[][2]={{0x8014e870,8},{0x80145546,1},{0x8014554c,4},{0x80145360,12},{0x80145410,8},{0x8014fcda,6},{0x80145545,1},{0x80145548,4},{0x80145554,8}
#ifdef F_DISPLAY_PACKETS
 ,{HEADER+20,8}
#endif
};
static void copy_bytes(volatile u8 *to,const volatile u8 *from,u32 n){while(n--)*to++=*from++;}
static int equal_bytes(const volatile u8 *a,const volatile u8 *b,u32 n){while(n--)if(*a++!=*b++)return 0;return 1;}
static void copy_from(volatile u8 *to,u32 from,u32 n){copy_bytes(to,(volatile u8*)from,n);}
static void copy_to(u32 to,const volatile u8 *from,u32 n){copy_bytes((volatile u8*)to,from,n);}
static u32 range(u32 p){
 if(p>=MAP_SCRIPT+0x12ba && p<MAP_SCRIPT+0x1370)return 1;
 if(p>=MAP_SCRIPT+0x1521 && p<MAP_SCRIPT+0x15c3)return 2;
 if(p>=(u32)miss_script && p<(u32)miss_script+sizeof(miss_script))return 4;
 return 0;
}
static int preflight(void){
 u32 i;
 if(M(CALLBACK,u32) || (M(HEADER,u32)&1) || M(HEADER+16,u32)!=POOL || M(HEADER+2,u16)!=64 || M(QCOUNT,u8))return 0;
#ifdef F_DISPLAY_PACKETS
 if(M(HEADER+4,u16)!=64 || M(HEADER+20,u32)!=0x801906e8 || M(HEADER+24,u32)!=0x8018fce8)return 0;
#endif
 if(M(HEADER+28,u32)!=0x8018e0e8 || M(HEADER+32,u32)!=0x8018d0e8 || M(0x801451c0,u32)!=0x8019c000 || !(M(0x8014f4b0,u32)&0x200))return 0;
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1)return 0;
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255)return 0;
 return 1;
}
static int display_prepare(void){
 u32 i,j,a,raw,flags,damage,special,primary_dead=0,table=M(0x801451c4,u32),units=M(0x801451d0,u32);
 f_display.prepared=0;
 if(!preflight() || table<0x80010000 || table>0x801ff9c0 || units<0x80010000 || units>0x801fe200)return 0;
 special=M(0x801453ed,u8);
 if(M(0x801453ec,u8)>=32 || (special>=32 && special<251) || special>253)return 0;
 f_display.mask=0;
 for(i=0;i<2;i++){
  j=1-i;a=M(0x801453b0+j,u8);if(a>=100)return 0;
  if(M(table+16*a+4,u32)&0x10000004u)return 0;
  if(((u32(*)(u32))0x8008077c)(a)!=255)return 0; /* original substitute lookup */
  raw=units+30*M(table+16*a+2,u8);
  flags=M(0x80145400+8*j,u16);damage=M(0x80145402+8*j,u16);
  f_display.sides[i].actor=a;f_display.sides[i].raw=raw;
  f_display.sides[i].hp=M(raw+22,u16);f_display.sides[i].damage=damage;
  f_display.sides[i].miss=0;
  if(i==1 && special>=251){if((flags&~0x2000u)||damage)return 0;continue;}
  if(i==1 && primary_dead)continue; /* Original commit suppresses a dead unit's counter impact. */
  if(i==0 && special==252)flags^=0x20; /* original guard result category */
  if(i==0 && special==253)flags^=0x30;
  flags&=~0x2005u;
  if(flags==2 && damage<f_display.sides[i].hp)f_display.mask|=1u<<i;
  else if(flags==10 && damage==f_display.sides[i].hp){f_display.mask|=1u<<i;if(!i)primary_dead=1;}
  else if(!flags && !damage){f_display.mask|=1u<<i;f_display.sides[i].miss=1;}
  else return 0;
 }
 if(f_display.sides[0].raw==f_display.sides[1].raw)return 0;
 f_display.phase=0;f_display.prepared=1;return 1;
}
static void lease_globals(int restore){
 u32 i,off=0;
 for(i=0;i<sizeof(leases)/sizeof(leases[0]);i++){
  if(restore)copy_to(leases[i][0],f_display.globals+off,leases[i][1]);
  else copy_from(f_display.globals+off,leases[i][0],leases[i][1]);
  off+=leases[i][1];
 }
 if(restore)M(SIGNAL,u32)=(M(SIGNAL,u32)&~7u)|f_display.globals[off];
 else f_display.globals[off]=(u8)(M(SIGNAL,u32)&7);
}
static int enqueue(u32 root){
 u32 i;if(M(QCOUNT,u8)>=32)return 0;
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)==255)break;
 if(i==32)return 0;
 ((void(*)(u32,u32,u32,u32,u32,u32,u32,u32))0x8005e258)(0,0x80,0,0,0,0,0xf011,root);
 return 1;
}
static void palette(u32 source,u32 dest,u32 count){
 u32 p=((u32(*)(u32,u32))0x8005ec00)(source>>8,source&255);
 ((void(*)(u32,u32,u32))0x8005e7f0)(dest,p,count);
}
static void miss_descriptors(void){
 u32 pass,c,y,x,w,n=0,p;
 for(pass=0;pass<2;pass++)for(c=0;c<4;c++)for(y=0;y<5;y++)for(x=0;x<3;){
  if(!(miss_rows[c][y]&(4u>>x))){x++;continue;}
  w=1;while(x+w<3 && (miss_rows[c][y]&(4u>>(x+w))))w++;
  p=0x8018eaceu+14*n++;
  M(p,u16)=5;M(p+2,u16)=13;M(p+4,u8)=99;M(p+5,u8)=pass?230:231;
  M(p+6,u8)=(u8)w;M(p+7,u8)=1;
  M(p+8,u16)=(u16)(7-c*4-x-(1-pass));M(p+10,u16)=(u16)(10-y-(1-pass));M(p+12,u16)=1;
  x+=w;
 }
 M(0x8018eaceu+14*(n-1)+12,u16)=0;
}
static int start_side(void){
 volatile struct DisplaySide *s=&f_display.sides[f_display.side];
 f_display.seen=0;f_display.delay=0;
 M(0x8014e870,u32)=0u-s->damage;M(0x8014e874,u16)=(u16)s->actor;M(0x8014e876,u16)=0x37;
 M(0x80145545,u8)=1;M(0x80145548,u32)=0x110230d2;M(0x80145546,u8)=0x38;M(0x8014554c,u32)=0x10d830d7;
 M(SIGNAL,u32)&=~7u;
 copy_to(0x8018eace,(volatile u8*)MAP_META,238);
 if(s->miss){miss_descriptors();palette(0x30d2,0x1102,1);f_display.phase=5;return enqueue((u32)miss_script);}
 if(!s->damage){f_display.phase=3;return enqueue(MAP_SCRIPT+0x12ba);}
 f_display.phase=1;return enqueue(MAP_SCRIPT+0x1521);
}
/* 0=cooperative wait, 1=finished, 2=pre-lease rejection, 3=active fault. */
static u32 display_step(void){
 u32 i,live=0,bits=0,r,signal;
 if(!f_display.prepared)return 2;
 if(f_display.phase==7){
  if(M(CALLBACK,u32) || M(QCOUNT,u8) || !equal_bytes(f_display.results,(volatile u8*)0x80145400,16)){f_display.fault=7;goto fault;}
  for(i=0;i<2;i++)if(!equal_bytes(f_display.raw[i],(volatile u8*)f_display.sides[i].raw,30)){f_display.fault=8;goto fault;}
  return 1;
 }
 if(f_display.phase==99)return 3;
 if(!f_display.phase){
  if(!f_display.mask)return 1;
  if(!preflight())return 2;
  for(i=0;i<2;i++)if(M(f_display.sides[i].raw+22,u16)!=f_display.sides[i].hp)return 2;
  copy_from(f_display.pool,POOL,2560);copy_from(f_display.meta,0x8018eace,DESC_BYTES);copy_from(f_display.meta+DESC_BYTES,0x8018d1a8,544);copy_from(f_display.meta+DESC_BYTES+544,0x8019e000,544);lease_globals(0);
#ifdef F_DISPLAY_PACKETS
  M(HEADER+20,u32)=(u32)f_display_packets[0];M(HEADER+24,u32)=(u32)f_display_packets[1];
#endif
  copy_from(f_display.results,0x80145400,16);
  for(i=0;i<2;i++)copy_from(f_display.raw[i],f_display.sides[i].raw,30);
  copy_to(0x8018eace,(volatile u8*)MAP_META,238);copy_to(0x8018d1a8,(volatile u8*)(MAP_META+238),544);copy_to(0x8019e000,(volatile u8*)(MAP_META+238),512);
  for(i=0;i<64;i++)((void(*)(u32))0x8005de34)(POOL+40*i);
  ((void(*)(void))0x8005a0d0)();
  f_display.ticks=0;f_display.side=(f_display.mask&1)?0:1;
  if(!start_side())goto fault;return 0;
 }
 if(++f_display.ticks>1800){f_display.fault=1;goto fault;}
 if(M(CALLBACK,u32)!=0x8005ae18 || M(HEADER+16,u32)!=POOL){f_display.fault=2;goto fault;}
 if(!equal_bytes(f_display.results,(volatile u8*)0x80145400,16)){f_display.fault=3;goto fault;}
 for(i=0;i<2;i++)if(!equal_bytes(f_display.raw[i],(volatile u8*)f_display.sides[i].raw,30)){f_display.fault=4;goto fault;}
 for(i=0;i<64;i++)if(M(POOL+40*i,u32)&1){
  r=range(M(POOL+40*i+16,u32))|range(M(POOL+40*i+20,u32));if(!r){f_display.fault=5;goto fault;}bits|=r;live=1;
 }
 for(i=0;i<32;i++)if(M(QUEUE+16*i+1,u8)!=255){if(!range(M(QUEUE+16*i+4,u32))){f_display.fault=6;goto fault;}live=1;}
 f_display.seen|=bits;signal=M(SIGNAL,u32);
 if(f_display.phase==1 && (f_display.seen&2) && (signal&2)){palette(0x3100,0x1100,16);f_display.phase=2;}
 else if(f_display.phase==2){if(!enqueue(MAP_SCRIPT+0x12ba))goto fault;f_display.phase=3;}
 else if(f_display.phase==3 && (f_display.seen&1) && (signal&1)){palette(0x30e2,0x1102,1);f_display.phase=4;f_display.delay=0;}
 else if(f_display.phase==5 && (f_display.seen&4) && (signal&1)){palette(0x30e2,0x1102,1);f_display.phase=4;f_display.delay=0;}
 else if(f_display.phase==4 && ++f_display.delay>=10 && !live && !M(QCOUNT,u8)){
  if(!f_display.side && (f_display.mask&2)){f_display.side=1;if(!start_side())goto fault;return 0;}
#ifdef F_DISPLAY_PACKETS
  ((int(*)(int))0x80109678u)(0); /* DrawSync: retire the last GPU packet user. */
#endif
  copy_to(POOL,f_display.pool,2560);lease_globals(1);((void(*)(void))0x8005a0f4)();
  copy_to(0x8018eace,f_display.meta,DESC_BYTES);copy_to(0x8018d1a8,f_display.meta+DESC_BYTES,544);copy_to(0x8019e000,f_display.meta+DESC_BYTES+544,544);f_display.phase=7;
 }
 return 0;
fault:f_display.phase=99;return 3;
}
