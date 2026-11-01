#include <assert.h>
#include <stdint.h>
#include <string.h>
#define HOST_TEST
typedef unsigned int u32;
typedef unsigned char u8;
static _Alignas(16) u8 arena[2048],reference[2048];
static int forwarded;
#include "f_fastmem.c"
int fastmem_ram(const void *p,u32 n){uintptr_t a=(uintptr_t)p,b=(uintptr_t)arena;return a>=b && a<b+sizeof arena && n<=b+sizeof arena-a;}
void *memcpy_native(void*d,const void*s,int n){(void)s;(void)n;forwarded++;return d;}
void *memset_native(void*d,int c,int n){(void)c;(void)n;forwarded++;return d;}
static void reset(void){for(unsigned i=0;i<sizeof arena;i++)arena[i]=reference[i]=(u8)(i*13+(i>>3));forwarded=0;}
int main(void){
 for(int offset=-31;offset<=31;offset++)for(unsigned align=0;align<4;align++)for(int n=0;n<=257;n++){
  unsigned s=512+align,d=s+offset;reset();
  for(int i=0;i<n;i++)reference[d+i]=reference[s+i];
  assert(f_memcpy(arena+d,arena+s,n)==arena+d);
  assert(!forwarded && !memcmp(arena,reference,sizeof arena));
 }
 for(unsigned align=0;align<4;align++)for(int n=0;n<=257;n++)for(int c=-1;c<=256;c+=257){
  reset();memset(reference+512+align,c,n);
  assert(f_memset(arena+512+align,c,n)==(n?arena+512+align:0));
  assert(!forwarded && !memcmp(arena,reference,sizeof arena));
 }
 reset();assert(f_memcpy(arena,0,-1)==arena);assert(!f_memset(arena,7,-1));
 assert(!f_memcpy(0,arena,32) && !f_memset(0,7,32) && !forwarded);
 assert(f_memcpy(arena+2000,arena,49)==arena+2000 && forwarded==1);
 assert(f_memcpy(arena,arena+2000,49)==arena && forwarded==2);
 assert(f_memset(arena+2000,7,49)==arena+2000 && forwarded==3);
 reset();for(int i=0;i<48;i++)reference[2000+i]=reference[i];
 f_memcpy(arena+2000,arena,48);assert(!forwarded && !memcmp(arena,reference,sizeof arena));
 reset();memset(reference,255,sizeof reference);f_memset(arena,-1,sizeof arena);
 assert(!forwarded && !memcmp(arena,reference,sizeof arena));return 0;
}
