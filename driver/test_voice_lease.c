#include "srwf_voice_lease.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
/* Guarded mock engine writer. Deliberately no MMIO or svs ownership shortcut. */
static int write_mock(struct svl_context *c,struct svl_token t,unsigned *engine,unsigned value){
 if(!svl_owned(c,t))return -1;
 engine[t.voice]=value;return 0;
}
int main(void){
 struct svl_context c,before;struct svl_batch b={0},other={0},failed={0},replacement={0};struct svl_token stale;
 unsigned mem[24]={0},copy[24],i;uint8_t v[]={3,7},o[]={11},bad[]={3,3};
 svl_init(&c);assert(svl_session(&c,1)==0);assert(svl_session(&c,1)==-1);
 assert(svl_observe(&c,3,SVL_ASSIGN)==0&&svl_observe(&c,7,SVL_ASSIGN)==0&&svl_observe(&c,11,SVL_ASSIGN)==0);
 assert(svl_prepare(&c,&other,100,o,1)==0&&svl_commit(&c,&other)==0);assert(write_mock(&c,other.tokens[0],mem,99)==0);
 before=c;assert(svl_prepare(&c,&failed,101,bad,2)==-1&&memcmp(&c,&before,sizeof c)==0);
 assert(svl_prepare(&c,&failed,101,v,2)==0);assert(svl_prepare(&c,&failed,101,bad,2)==-1);assert(svl_commit(&c,&failed)==-1);
 assert(svl_prepare(&c,&b,101,v,2)==0);assert(!c.slots[3].leased&&!c.slots[7].leased);assert(svl_commit(&c,&b)==0);
 for(i=0;i<b.count;i++)assert(write_mock(&c,b.tokens[i],mem,42)==0);
 for(i=0;i<24;i++)assert(mem[i]==(i==3||i==7?42:i==11?99:0));
 stale=b.tokens[0];memcpy(copy,mem,sizeof mem);
 /* Same owner/program/key may be unchanged: observer epoch alone rejects ABA. */
 assert(svl_observe(&c,3,SVL_RELEASE)==0&&svl_observe(&c,3,SVL_ASSIGN)==0);
 assert(!svl_owned(&c,stale)&&write_mock(&c,stale,mem,777)==-1&&memcmp(copy,mem,sizeof mem)==0);
 assert(svl_prepare(&c,&replacement,101,v,1)==0&&svl_commit(&c,&replacement)==0);
 svl_cancel(&c,&b);assert(svl_owned(&c,replacement.tokens[0])&&svl_owned(&c,other.tokens[0]));assert(!svl_owned(&c,b.tokens[1]));
 stale=replacement.tokens[0];svl_cancel(&c,&replacement);assert(!svl_owned(&c,stale));
 assert(svl_prepare(&c,&replacement,101,v,1)==0&&svl_commit(&c,&replacement)==0);
 assert(!svl_owned(&c,stale));svl_cancel(&c,&replacement);
 /* Partial multilayer validation failure grants no earlier layer lease. */
 assert(svl_prepare(&c,&failed,102,v,2)==0);assert(svl_observe(&c,7,SVL_ASSIGN)==0);before=c;
 assert(svl_commit(&c,&failed)==-1&&memcmp(&c,&before,sizeof c)==0);assert(!c.slots[3].leased&&!c.slots[7].leased&&svl_owned(&c,other.tokens[0]));svl_cancel(&c,&failed);
 assert(svl_prepare(&c,&b,103,v,2)==0);assert(svl_session(&c,2)==0);before=c;
 assert(svl_commit(&c,&b)==-1&&memcmp(&c,&before,sizeof c)==0);assert(write_mock(&c,other.tokens[0],mem,1)==-1);
 assert(svl_observe(&c,24,SVL_ASSIGN)==-1);c.slots[3].epoch=UINT64_MAX;
 assert(svl_observe(&c,3,SVL_ASSIGN)==-1&&c.poisoned);assert(svl_prepare(&c,&b,104,v,2)==-1);
 puts("voice lease host tests passed: isolation, stale no-writes, same-tuple ABA, cancellation, atomic metadata commit, epoch overflow");return 0;
}
