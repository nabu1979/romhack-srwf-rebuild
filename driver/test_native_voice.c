#include "srwf_native_voice.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static struct svl_context l;static struct svs_adapter s;static struct snv_binding b;
static unsigned enters,exits;static int enabled=1,mode;static uint8_t records[1296],shadow[384],dirty[24],kon[4],kof[4],ctx[176];
static int enter(void*p){(void)p;enters++;return enabled;}
static void exit_(void*p){(void)p;exits++;}
static void wr(uint8_t*p,unsigned x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}
static int32_t on(void*p,uint16_t owner,uint16_t vab,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan){
 uint8_t*r=records+54*3;(void)p;assert(owner==2&&vab==1&&velocity==64&&pan==64);assert(ctx[23]==0&&ctx[96]==127);
 if(mode==1)return -1;
 if(mode!=2)srwf_native_alloc_observe(3);
 r[29]=1;wr(r+16,owner);wr(r+24,vab);wr(r+20,program);wr(r+14,key);kon[0]|=8;
 return mode==3?24:8;
}
int main(void){
 struct sov_masks masks;struct snv_api api={0,enter,exit_,on};struct svs_values x={100,200,610,0x27ff,0xcfaa};uint8_t copy[sizeof records];
 svl_init(&l);assert(!svl_session(&l,1));assert(!svs_init(&s,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&s,1));assert(!sov_masks_init(&masks,kon,4,kof,4));
 ctx[0x26]=1;snv_observer_bind(&l);assert(!snv_init(&b,&l,&s,masks,api,ctx,1,2,1));ctx[23]=9;wr(ctx+96,55);
 assert(!snv_note_on(&b,4,60,64,64,x,1));assert(ctx[23]==9&&ctx[96]==55);assert(enters==1&&exits==1);assert(shadow[3*16]==100&&dirty[3]==0x35);
 assert(!snv_apply(&b,1,x));kon[0]|=2;kof[0]|=4;assert(!snv_note_off(&b,1));assert(kon[0]==2&&kof[0]==12);
 enabled=0;assert(!snv_note_on(&b,4,60,64,64,x,2));{unsigned n=exits;assert(!snv_apply(&b,2,x));assert(exits==n);}
 /* Same tuple reallocation invalidates old lease without touching foreign voice. */
 srwf_native_alloc_observe(3);memcpy(copy,records,sizeof copy);assert(snv_apply(&b,2,x)==1);assert(!memcmp(copy,records,sizeof copy));
 mode=1;memcpy(copy,records,sizeof copy);assert(snv_note_on(&b,4,60,64,64,x,3)==1);assert(!memcmp(copy,records,sizeof copy));
 /* Missing observer after native success cannot be rolled back blindly. */
 mode=2;assert(snv_note_on(&b,4,60,64,64,x,4)==-2);assert(b.fault&&records[3*54+29]==1);assert(snv_note_on(&b,4,60,64,64,x,5)==-1);
 puts("native voice: critical nesting, ownership/ABA, exhaustion, unknown-side-effect checks passed");return 0;
}
