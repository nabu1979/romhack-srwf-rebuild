#!/usr/bin/env python3
"""Exercise the actual generated MISS descriptor writer and reverse GPU order."""
import argparse,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);a=p.parse_args()
s=a.source.read_text();begin=s.index('static void miss_descriptors(void)');end=s.index('static int start_side',begin)
rows=s[s.index('static const u8 miss_rows'):s.index('static const u8 miss_script')]
c='''#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;typedef uint16_t u16;typedef uint8_t u8;
static union {u32 align;u8 bytes[64*14];} mem;
#define M(a,t) (*(t*)(mem.bytes+(a)-0x8018eaceu))
'''+rows+s[begin:end]+'''
int main(void){
 unsigned char actual[8][18],expected[8][18];unsigned i,c,y,x,n=0;
 memset(actual,2,sizeof(actual));memset(expected,2,sizeof(expected));miss_descriptors();
 do {unsigned p=14*n;assert(mem.bytes[p+4]==99);assert(mem.bytes[p+5]==(n<23?230:231));assert(mem.bytes[p+6]>=1 && mem.bytes[p+6]<=3);assert(mem.bytes[p+7]==1);n++;assert(n<=46);}while(*(u16*)(mem.bytes+14*(n-1)+12));assert(n==46);
 /* Native linked list insertion reverses emission order. */
 for(i=n;i-- >0;){u8 *p=mem.bytes+14*i;unsigned dx=7-*(int16_t*)(p+8),dy=10-*(int16_t*)(p+10);assert(dx+p[6]<=18 && dy<8);for(x=0;x<p[6];x++)actual[dy][dx+x]=p[5]==230;}
 for(i=0;i<2;i++)for(c=0;c<4;c++)for(y=0;y<5;y++)for(x=0;x<3;x++)if(miss_rows[c][y]&(4u>>x))expected[y+1-i][c*4+x+1-i]=i;
 assert(memcmp(actual,expected,sizeof(actual))==0);return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
 f=Path(td)/'test.c';f.write_text(c);binary=Path(td)/'test'
 subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(f),'-o',str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
