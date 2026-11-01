/* Private cooperative MAIN scheduling experiment; not an IRQ dispatcher. */
#include <stdint.h>
typedef uint32_t u;
volatile u yield_service, yield_count, yield_calls, yield_served, yield_guarded;
volatile u yield_rows[1024][12];
static u in_service, last_frame=0xffffffffu, service_frame=0xffffffffu;
static u word(u a){return *(volatile u *)(uintptr_t)a;}
int main_wait(int mode){
 u frame=word(0x8012eba4),n;
 ++yield_calls;
 if(frame!=last_frame && yield_count<1024){
  last_frame=frame;n=yield_count++;
  volatile u*r=yield_rows[n];
  r[0]=frame;r[1]=(u)(uintptr_t)__builtin_return_address(0);r[2]=(u)mode;
  r[3]=word(0x8057db40);r[4]=word(0x8057db44);
  r[5]=word(0x8057a734);r[6]=word(0x8057a724);r[7]=word(0x8057a73c);
  r[8]=word(0x1f801814);r[9]=word(0x80145354);r[10]=yield_served;
  r[11]=word(0x801501ec);
 }
 if(yield_service && !in_service && frame!=service_frame &&
    (yield_service==2 || (mode>=0 && mode!=1))){
  /* Busy/unbound runtime must not re-enter a partially built song. */
  u status=word(0x8057a73c);
  if((status&0xffffff00u)==0x100u){
   int cookie=((int(*)(void))0x80211e80u)();
   if(cookie==1){
    ((void(*)(void))0x80211eb0u)();
    service_frame=frame;in_service=1;++yield_served;
    ((void(*)(void))0x80211b68u)();
    in_service=0;
   }else ++yield_guarded;
  }
 }
 return ((int(*)(int))0x8070f000u)(mode);
}
