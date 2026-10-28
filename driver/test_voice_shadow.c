#include "srwf_voice_shadow.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){
 uint8_t r[54*24]={0},s[16*24]={0},d[24]={0},before[16*24];struct svs_adapter a;struct svs_values x={100,200,4096,0xabcd,0x9876};unsigned v=7,i;
 assert(svs_init(&a,r,sizeof r,s,sizeof s,d,sizeof d)==0);assert(svs_generation(&a,1)==0);
 r[v*54+29]=1;r[v*54+16]=2;r[v*54+24]=3;r[v*54+20]=4;r[v*54+14]=60;
 assert(svs_claim(&a,1,v,1,2,3,4,60)==0);d[v]=8;s[v*16+6]=0x55;s[v*16+7]=0x66;
 assert(svs_apply(&a,1,v,1,x)==0&&d[v]==0x3d&&s[v*16+6]==0x55&&s[v*16+7]==0x66&&r[v*54+4]==0&&r[v*54+5]==16);
 for(i=0;i<24;i++)if(i!=v){unsigned j;assert(!d[i]);for(j=0;j<16;j++)assert(!s[i*16+j]);}
 /* Simulate consumed Flush; unchanged refresh must not resend ADSR. */
 d[v]=0;assert(!svs_apply(&a,1,v,1,x)&&d[v]==0x05);
 d[v]=0;x.adsr1^=1;assert(!svs_apply(&a,1,v,1,x)&&d[v]==0x35);
 d[v]=0;x.adsr2^=1;assert(!svs_apply(&a,1,v,1,x)&&d[v]==0x35);
 d[v]=0x38;assert(!svs_apply(&a,1,v,1,x)&&d[v]==0x3d); /* preserve pending foreign/native bits */
 memcpy(before,s,sizeof s);assert(svs_apply(&a,2,v,1,x)==-1);assert(svs_apply(&a,1,24,1,x)==-1);
 r[v*54+16]=1;assert(!svs_owned(&a,1,v,1));assert(svs_apply(&a,1,v,1,x)==-1);r[v*54+16]=2;
 r[v*54+30]=1;assert(svs_apply(&a,1,v,1,x)==-1);r[v*54+30]=0;
 x.pitch=0x4000;assert(svs_apply(&a,1,v,1,x)==-1);x.pitch=4096;
 assert(memcmp(before,s,sizeof s)==0);assert(svs_claim(&a,1,v,2,2,3,4,60)==0);assert(!svs_owned(&a,1,v,1)&&svs_owned(&a,1,v,2));
 d[v]=0;assert(!svs_claim(&a,1,v,3,2,3,4,60)&&d[v]==0x30);assert(!svs_apply(&a,1,v,3,x)&&d[v]==0x35);
 r[v*54+29]=2;assert(svs_apply(&a,1,v,2,x)==-1);r[v*54+29]=1;
 assert(svs_generation(&a,2)==0&&!svs_owned(&a,2,v,2));assert(svs_generation(&a,2)==-1);
 puts("voice shadow tests passed");return 0;
}
