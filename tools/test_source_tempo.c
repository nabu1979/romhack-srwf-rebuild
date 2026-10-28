/* Asset-free isolated host tests; no emulator or original data. */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "srwf_source_tempo.h"
static const struct srwf_source_tempo_segment table[] = {
 {3,480000},{0,240000},{4,331491}
};
int main(void) {
 struct srwf_source_tempo s, before, a, b;
 struct srwf_source_tempo_result r, saved, ar, br;
 struct srwf_source_tempo_segment bad[] = {{1u<<24,480000}};
 uint32_t i;
 assert(!srwf_source_tempo_init(&s,table,3,480,1,0,512));
 assert(!srwf_source_tempo_step(&s,&r));
 assert(!r.transition && r.remaining_q8==0 && r.segment==0);
 assert(!srwf_source_tempo_step(&s,&r));
 assert(r.transition && r.segment==1 && !r.remaining_q8);
 assert(r.decrement_q8==512 && r.note_path_increment_q8==1024);
 assert(!srwf_source_tempo_step(&s,&r));
 assert(r.transition && r.segment==2 && r.remaining_q8==1024);
 assert(r.note_path_increment_q8==512000u/(331491u/480u));
 assert(r.note_path_increment_q8!=(512000u*480u)/331491u);
 assert(!srwf_source_tempo_init(&s,table,3,480,1,2,1));
 assert(!srwf_source_tempo_step(&s,&r));
 assert(r.transition && r.segment==1 && r.remaining_q8==0);
 /* Independent tail wrap goes to loop_index, not first segment. */
 assert(!srwf_source_tempo_init(&s,table,3,480,1,1,UINT32_MAX));
 assert(!srwf_source_tempo_step(&s,&r));
 assert(!r.transition && r.remaining_q8==UINT32_MAX-1024);
 before=s; memset(&r,0xa5,sizeof r); saved=r;
 assert(srwf_source_tempo_init(&s,bad,1,480,0,0,0)==-1);
 assert(!memcmp(&s,&before,sizeof s));
 assert(srwf_source_tempo_init(&s,table,3,0,0,0,0)==-1);
 assert(srwf_source_tempo_init(&s,table,3,480,3,0,0)==-1);
 assert(srwf_source_tempo_init(&s,table,3,480,0,3,0)==-1);
 assert(srwf_source_tempo_init(&s,table,0,480,0,0,0)==-1);
 assert(srwf_source_tempo_init(&s,table,UINT32_MAX,480,0,0,0)==-1);
 assert(srwf_source_tempo_init(&s,0,3,480,0,0,0)==-1);
 assert(srwf_source_tempo_step(&s,0)==-1);
 s.increment_q8++; before=s;
 assert(srwf_source_tempo_step(&s,&r)==-1);
 assert(!memcmp(&s,&before,sizeof s) && !memcmp(&r,&saved,sizeof r));
 assert(!srwf_source_tempo_init(&a,table,3,480,1,0,2000)); b=a;
 for(i=0;i<10000;i++) {
  /* Arbitrary external note-loop events have no tempo-state operation. */
  assert(!srwf_source_tempo_step(&a,&ar));
  assert(!srwf_source_tempo_step(&b,&br));
  assert(!memcmp(&ar,&br,sizeof ar));
 }
 puts("source tempo C: passed (asset-free, isolated)");
 return 0;
}
