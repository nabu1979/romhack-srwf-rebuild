#include "srwf_score_stream.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void put32(uint8_t *p,uint32_t v){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(v>>(i*8));}
static uint8_t b[128];
static uint32_t fixture(void){
 static const uint8_t body[]={0,0x50,0x20,0xa1,7,0, 0,0x13,60,100,1,2,0,0x10,0x81,0x70, 0,0x23,10,64, 1,0x33,1, 0,0x43,0xff,0xff};
 memset(b,0,sizeof b);memcpy(b,"SFSC",4);put32(b+4,1);put32(b+8,480);put32(b+12,0);put32(b+16,1000);put32(b+20,5);put32(b+24,sizeof body);memcpy(b+28,body,sizeof body);return 28+sizeof body;
}
int main(int argc,char **argv){
 struct sfsc_stream s;struct sfsc_cursor c,snapshot;struct sfsc_event e;uint32_t n=fixture(),i;
 assert(sfsc_open(&s,b,n,2,3)==0);assert(s.ppqn==480&&s.loop_start==0);
 sfsc_begin(&c);assert(sfsc_next(&s,&c,&e)==1&&e.kind==SFSC_TEMPO&&e.tempo==500000);
 snapshot=c;assert(sfsc_next(&s,&c,&e)==1&&e.kind==SFSC_NOTE&&e.channel==3&&e.duration==240&&e.pitch==4096);
 c=snapshot;assert(sfsc_next(&s,&c,&e)==1&&e.key==60);
 assert(sfsc_next(&s,&c,&e)==1&&e.controller==10);assert(sfsc_next(&s,&c,&e)==1&&e.program==1&&e.tick==1);assert(sfsc_next(&s,&c,&e)==1&&e.bend==-1);assert(sfsc_next(&s,&c,&e)==0);
 for(i=0;i<n;i++){fixture();assert(sfsc_open(&s,b,i,2,3)==-1);}
 fixture();b[29]=0x51;assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();b[29]=0x60;assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();b[36]=128;assert(sfsc_open(&s,b,n,2,3)==-1); /* key */
 fixture();b[38]=2;assert(sfsc_open(&s,b,n,2,3)==-1); /* program */
 fixture();b[39]=3;assert(sfsc_open(&s,b,n,2,3)==-1); /* sample */
 fixture();b[41]=0x40;assert(sfsc_open(&s,b,n,2,3)==-1); /* pitch */
 fixture();put32(b+12,1000);assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();put32(b+16,0);put32(b+12,UINT32_MAX);assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();memset(b+28,255,5);assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();put32(b+8,0);assert(sfsc_open(&s,b,n,2,3)==-1);
 fixture();assert(sfsc_open(&s,b,n,2,3)==0);sfsc_begin(&c);snapshot=c;b[29]=0x60;memset(&e,0x5a,sizeof e);assert(sfsc_next(&s,&c,&e)==-1&&memcmp(&c,&snapshot,sizeof c)==0&&e.kind==0x5a);
 if(argc==2){FILE *f=fopen(argv[1],"rb");long z;uint8_t *data;assert(f);assert(fseek(f,0,SEEK_END)==0);z=ftell(f);assert(z>=28&&z<1000000);rewind(f);data=malloc((size_t)z);assert(data&&fread(data,1,(size_t)z,f)==(size_t)z);fclose(f);assert(sfsc_open(&s,data,(uint32_t)z,128,256)==0);sfsc_begin(&c);i=0;while(sfsc_next(&s,&c,&e)==1)i++;assert(i==s.count);printf("private stream: %u events, %u bytes\n",i,s.size);free(data);}
 puts("score stream tests passed");return 0;
}
