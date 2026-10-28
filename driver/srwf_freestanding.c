/* Compiler structure-copy support; no dependency on game libc. */
#include <stddef.h>
void *memcpy(void *dst,const void *src,size_t n){volatile unsigned char*d=dst;const volatile unsigned char*s=src;size_t i;for(i=0;i<n;i++)d[i]=s[i];return dst;}
void *memset(void *dst,int c,size_t n){volatile unsigned char*d=dst;size_t i;for(i=0;i<n;i++)d[i]=(unsigned char)c;return dst;}
