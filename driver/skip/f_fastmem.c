/* Replace only F's BIOS memcpy/memset veneers. Fast paths are restricted to
 * cached original RAM, with the BIOS's signed length and return conventions.
 * No audio dispatch here: these routines may run inside partial transactions.
 * Forward copying, including overlapping buffers, matches the bytewise BIOS.
 */
typedef u32 alias_word __attribute__((__may_alias__));
#ifdef HOST_TEST
extern void *memcpy_native(void *,const void *,int);
extern void *memset_native(void *,int,int);
extern int fastmem_ram(const void *,u32);
#else
__attribute__((naked)) void *memcpy_native(void *d,const void *s,int n){
 __asm__ volatile(".set noreorder\naddiu $t2,$zero,160\njr $t2\naddiu $t1,$zero,42\nnop\n");
}
__attribute__((naked)) void *memset_native(void *d,int c,int n){
 __asm__ volatile(".set noreorder\naddiu $t2,$zero,160\njr $t2\naddiu $t1,$zero,43\nnop\n");
}
static int fastmem_ram(const void *p,u32 n){
 u32 a=(u32)p;return a>=0x80000000u && a<0x80200000u && n<=0x80200000u-a;
}
#endif
void *f_memcpy(void *destination,const void *source,int length){
 u8 *d=destination;const u8*s=source;u32 n;
 if(!destination)return destination;
 if(length<=0)return destination;
 n=(u32)length;
 if(!fastmem_ram(d,n)||!fastmem_ram(s,n))return memcpy_native(d,s,length);
 if((((__UINTPTR_TYPE__)d^(__UINTPTR_TYPE__)s)&3u)==0){
  while(n && ((__UINTPTR_TYPE__)d&3u)){*d++=*s++;--n;}
  while(n>=16){
   /* Separate load/store pairs preserve forward overlap with distance 4/8/12. */
   ((alias_word*)d)[0]=((const alias_word*)s)[0];
   ((alias_word*)d)[1]=((const alias_word*)s)[1];
   ((alias_word*)d)[2]=((const alias_word*)s)[2];
   ((alias_word*)d)[3]=((const alias_word*)s)[3];d+=16;s+=16;n-=16;
  }
  while(n>=4){*(alias_word*)d=*(const alias_word*)s;d+=4;s+=4;n-=4;}
 }
 while(n--)*d++=*s++;
 return destination;
}
void *f_memset(void *destination,int value,int length){
 u8*d=destination;u32 n,v;
 if(!destination||length<=0)return (void*)0;
 n=(u32)length;
 if(!fastmem_ram(d,n))return memset_native(d,value,length);
 v=(u8)value;v|=v<<8;v|=v<<16;
 while(n && ((__UINTPTR_TYPE__)d&3u)){*d++=(u8)value;--n;}
 while(n>=16){((alias_word*)d)[0]=v;((alias_word*)d)[1]=v;((alias_word*)d)[2]=v;((alias_word*)d)[3]=v;d+=16;n-=16;}
 while(n>=4){*(alias_word*)d=v;d+=4;n-=4;}
 while(n--)*d++=(u8)value;
 return destination;
}
