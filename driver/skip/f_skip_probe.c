/* Diagnostic enemy-prompt adapter. No display or distribution loader yet. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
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
};
volatile struct SkipState f_skip;
static int owner(void) {
 u32 i;
 if(M(0x80145418,u32)!=f_skip.depth) return 0;
 for(i=0;i<6;i++) if(M(0x801479c8+4*i,u32)!=f_skip.prefix[i]) return 0;
 return 1;
}
u32 f_skip_enemy(void) {
 u32 i,result;u16 original;
 /* Every new prompt after acceptance invalidates its unconsumed request. */
 if(f_skip.phase==2) {f_skip.phase=0;f_skip.cancelled++;}
 if(M(0x80145410,u32)!=0x80011a4e || M(0x80145418,u32)!=6 ||
    M(0x801479dc,u32)!=0x800174ad || M(0x801454a2,u8)!=11 ||
    M(0x8014a3d3,u8)!=0 || M(0x80145498,u16)!=0) {
  f_skip.phase=0;return native_call(0x80068ea4);
 }
 if(M(0x8014564c,u16)==0) {
  f_skip.phase=1;f_skip.depth=6;
  for(i=0;i<6;i++)f_skip.prefix[i]=M(0x801479c8+4*i,u32);
 } else if(f_skip.phase==1 && owner() && M(0x8014564c,u16)==0x80 && M(0x8014564a,u16)==0x80) {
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
  f_skip.phase=3;f_skip.bypassed++;M(0x8014771c,u32)&=~0x100u;
 }
 return result;
}
u32 f_skip_calculation(void) {
 f_skip.calculations++;return native_call(0x800940d8);
}
u32 f_skip_commit(void) {
 f_skip.last_commit_operand=M(0x80145410,u32);f_skip.commits++;
 if(f_skip.phase==3)f_skip.phase=0;
 return native_call(0x800957a8);
}
