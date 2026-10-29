#define main original_adapter_main
#include "generated/test_layer_native.c"
#undef main
#include "lfo_player.h"
#include <stdlib.h>
static struct slp2_native bridge;static struct sln_adapter adapter;static struct slr_pool pool;static struct slp_state state;
static struct slfo_state initial[24];static uint16_t initial_words[24];static uint8_t octave[192],fns[1536];
static struct srp_tables tables={octave,fns,192,1536};
static struct slp_region rr[2]={{0,0,0,127,0,0,7,0,0,0},{0,0,0,127,0,0,7,0,0,0}};
static struct slp_keyfit kk[2]={{0,60,0x27ff,0xcfaa},{1,60,0x17ff,0xafaa}};
static const struct slp_bend bb[1]={{0,4096}};static uint8_t vel[1][128],ranges[1]={0};
static const struct slp_profile profile={rr,kk,bb,(const uint8_t(*)[128])vel,ranges,2,2,1,1,1};
static struct sln_region mapping[2];static struct slm_region metadata[2];
static void start(unsigned generation,unsigned now){
 unsigned i,ch;struct sov_masks masks;struct snv_api api={0,enter,exit_,on};
 memset(records,0,sizeof records);memset(shadow,0,sizeof shadow);memset(dirty,0,sizeof dirty);memset(kon,0,sizeof kon);memset(kof,0,sizeof kof);memset(ctx,0,sizeof ctx);mode=0;calls=0;
 svl_init(&lease);assert(!svl_session(&lease,1));assert(!svs_init(&shadow_adapter,records,sizeof records,shadow,sizeof shadow,dirty,sizeof dirty));assert(!svs_generation(&shadow_adapter,1));assert(!sov_masks_init(&masks,kon,4,kof,4));ctx[0x26]=1;snv_observer_bind(&lease);assert(!snv_init(&native,&lease,&shadow_adapter,masks,api,ctx,1,2,1));
 for(i=0;i<128;i++)vel[0][i]=(uint8_t)(i?i:1);
 memset(mapping,0,sizeof mapping);memset(metadata,0,sizeof metadata);
 for(i=0;i<2;i++){
  rr[i].lfo=(uint16_t)((31<<11)|(6<<8)|(1<<1)|(7<<5)|(2<<3)|(i?0:1));mapping[i].key_high=127;
  for(ch=0;ch<16;ch++)mapping[i].native_program[ch]=-1;mapping[i].native_program[0]=(int16_t)(4+i);
  metadata[i].ratio_numerator=metadata[i].ratio_denominator=1;metadata[i].unity_key=60;metadata[i].hardware_lfo=(31<<10)|(1<<8)|(6<<5)|(2<<3)|7;
 }
 for(i=0;i<24;i++){initial[i].counter=(uint8_t)(i*10);initial[i].timer=(uint16_t)(1+i);initial_words[i]=0;}
 assert(!slr_init(&pool,now,initial,initial_words));assert(!slp2_init(&state,&profile));sln_init(&adapter);slp2_native_init(&bridge);
 assert(!slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,generation,now));
 assert(bridge.quality_flags==15&&bridge.fastest_period_samples==256);
}
static struct sfl_event note(unsigned region){struct sfl_event e={0};e.kind=SFL_NOTE;e.key=60;e.velocity=100;e.region=(uint16_t)region;e.pitch=999;return e;}
static struct sfl_event cc(unsigned controller,unsigned value){struct sfl_event e={0};e.kind=SFL_CONTROLLER;e.controller=(uint8_t)controller;e.value=(uint8_t)value;return e;}
static unsigned shadow_pitch(unsigned v){return shadow[v*16+4]|shadow[v*16+5]<<8;}
static void load_tables(const char*path){FILE*f=fopen(path,"rb");assert(f);assert(!fseek(f,0x3c34,SEEK_SET));assert(fread(octave,1,192,f)==192&&fread(fns,1,1536,f)==1536);assert(!fclose(f));}
int main(int argc,char**argv){
 struct sfl_event e,c;unsigned i,id,call_count;struct slr_pool before;uint8_t sh[384],rec[1296];
 assert(argc==2);load_tables(argv[1]);original_adapter_main();
 start(100,1000);assert(!sln_tail_mode(&adapter,1));e=note(0);c=cc(1,127);
 assert(!sln_control(&adapter,100,&c));voice=3;assert(!sln_on(&adapter,100,1,&e));assert(shadow_pitch(3)==4096); /* no CC1 channel default */
 assert(!sln_control(&adapter,100,&c));assert(shadow_pitch(3)!=4096);voice=4;assert(!sln_on(&adapter,100,2,&e));assert(shadow_pitch(4)==4096);
 voice=5;e=note(1);assert(!sln_on(&adapter,100,3,&e));assert(shadow_pitch(5)!=4096);
 assert(!slp2_native_refresh(&bridge,100,1050));before=pool;memcpy(sh,shadow,sizeof sh);assert(!slp2_native_refresh(&bridge,100,1050));assert(!memcmp(&before,&pool,sizeof pool)&&!memcmp(sh,shadow,sizeof sh));
 assert(sln_refresh(&adapter,100,0x80000000)==-1);assert(slp2_native_clock(&bridge,100,1049)==-1);assert(slp2_native_clock(&bridge,99,1051)==-1);assert(bridge.at_sample==1050);
 sln_off(&adapter,100,1);assert(adapter.tails[3].token.valid&&pool.voices[3].active&&bridge.valid[3]);assert(pool.voices[3].identity.epoch+1==adapter.tails[3].token.epoch);
 memcpy(sh,shadow,sizeof sh);dirty[3]=0;assert(!slp2_native_refresh(&bridge,100,1080));assert(dirty[3]==5&&!memcmp(sh+3*16+8,shadow+3*16+8,4));
 c=cc(1,0);assert(!sln_control(&adapter,100,&c));assert(shadow_pitch(3)==4096&&shadow_pitch(4)==4096&&shadow_pitch(5)!=4096);
 /* Foreign allocator invalidates SRT proof; no shadow/record write, pure owner retired. */
 srwf_native_alloc_observe(3);memcpy(sh,shadow,sizeof sh);memcpy(rec,records,sizeof rec);assert(!slp2_native_refresh(&bridge,100,1090));assert(!adapter.tails[3].token.valid&&!bridge.valid[3]&&!pool.voices[3].active);assert(!memcmp(sh+48,shadow+48,16)&&!memcmp(rec+162,records+162,54));
 /* Same target slot reused: no oscillator reset, new exact epoch only. */
 before=pool;voice=4;e=note(1);assert(!sln_on(&adapter,100,4,&e));assert(pool.voices[4].oscillator.counter==before.voices[4].oscillator.counter&&pool.voices[4].oscillator.timer==before.voices[4].oscillator.timer);assert(pool.voices[4].identity.note==4&&adapter.stolen>=1);
 sln_cancel(&adapter,100);assert(!adapter.bound);for(i=0;i<24;i++)assert(!pool.voices[i].active&&!bridge.valid[i]);before=pool;
 assert(!slp2_init(&state,&profile));assert(!slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,101,1090));assert(!memcmp(&before,&pool,sizeof pool));voice=4;assert(!sln_on(&adapter,101,5,&e));assert(pool.voices[4].oscillator.counter==before.voices[4].oscillator.counter);sln_cancel(&adapter,101);
 /* Failed admission is atomic and does not reset the engine oscillator pool. */
 {struct sln_adapter old_adapter;struct slp2_native old_bridge;struct slm_region bad[2];struct srp_tables bad_tables=tables;
  old_adapter=adapter;old_bridge=bridge;before=pool;memcpy(bad,metadata,sizeof bad);bad[0].hardware_lfo^=0x400;
  assert(slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,bad,&tables,&pool,102,1090)==-1);
  bad_tables.packed_count=191;assert(slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&bad_tables,&pool,102,1090)==-1);
  assert(slp2_native_bind(&bridge,&adapter,&native,mapping,1,&state,metadata,&tables,&pool,102,1090)==-1);
  assert(slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,102,1089)==-1);
  mapping[0].sample=1;assert(slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,102,1090)==-1);mapping[0].sample=0;
  assert(!memcmp(&old_adapter,&adapter,sizeof adapter)&&!memcmp(&old_bridge,&bridge,sizeof bridge)&&!memcmp(&before,&pool,sizeof pool));
 }
 /* All 24 allocation slots and clock wrap; no special low/high register half. */
 start(102,0xfffffff0u);assert(!slp2_native_clock(&bridge,102,20));e=note(1);for(i=0;i<24;i++){voice=i;assert(!sln_on(&adapter,102,i+1,&e));assert(pool.voices[i].identity.note==i+1);}
 assert(!slp2_native_refresh(&bridge,102,21));sln_cancel(&adapter,102);for(i=0;i<24;i++)assert(!pool.voices[i].active);
 /* Preflight rejects bad keyfit and impossible pitch before native call. */
 start(103,0);e=note(0);e.key=61;call_count=calls;before=pool;memcpy(sh,shadow,sizeof sh);assert(sln_on(&adapter,103,1,&e)==-1&&calls==call_count&&!native.fault&&!adapter.unresolved);assert(!memcmp(&before,&pool,sizeof pool)&&!memcmp(sh,shadow,sizeof sh));sln_cancel(&adapter,103);
 start(104,0);e=note(0);metadata[0].ratio_numerator=1000;call_count=calls;assert(sln_on(&adapter,104,1,&e)==-1&&calls==call_count&&!native.fault);sln_cancel(&adapter,104);
 /* Exhaustion has no phase claim; explicit old drop policy retained. */
 start(105,0);e=note(0);mode=1;before=pool;assert(!sln_on(&adapter,105,1,&e));assert(adapter.dropped==1&&!adapter.fault&&!memcmp(&before,&pool,sizeof pool));mode=0;sln_cancel(&adapter,105);
 /* Post-native auto conflict: keep pool/native claim and unresolved lifetime. */
 start(106,0);e=note(1);voice=6;mode=2;assert(sln_on(&adapter,106,1,&e)==-1);assert(adapter.fault&&adapter.unresolved&&adapter.bound&&native.fault&&pool.voices[6].active);assert(slp2_native_clock(&bridge,106,1)==0);
 sln_cancel(&adapter,106);assert(adapter.bound&&bridge.valid[6]);wr(records+6*54+30,0);sln_cancel(&adapter,106);assert(adapter.bound&&adapter.unresolved&&!bridge.valid[6]&&!pool.voices[6].active);assert(slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,107,1)==-1);
 /* Existing source-clock first/steady loop invokes the same opt-in callbacks.
  * Sample clock is explicitly advanced by caller, never derived from Q32 phase. */
 start(108,0);
 {struct slc_player clock;struct slc_io io={&adapter,sln_on,sln_off,sln_control,sln_cancel};struct sfl_stream first,steady;struct sfl_region regions[2]={{0,0},{0,0}};struct srwf_source_tempo tempo;struct srwf_source_tempo_segment segment={100,480000};uint32_t generation;
 uint8_t fa[39]={83,70,83,67,2,0,0,0,224,1,0,0,0,0,0,0,4,0,0,0,1,0,0,0,11,0,0,0,0,16,60,100,0,0,0,16,0,0,1};uint8_t sa[39];memcpy(sa,fa,sizeof sa);sa[36]=1;
 sln_cancel(&adapter,108);sln_init(&adapter);slp2_native_init(&bridge);assert(!sfl_open(&first,fa,sizeof fa,1,1,regions,2));assert(!sfl_open(&steady,sa,sizeof sa,1,1,regions,2));assert(!srwf_source_tempo_init(&tempo,&segment,1,480,0,0,25600));slc_init(&clock);assert(!slc_start(&clock,&first,&steady,&tempo,0,native.last_note,io,&generation));assert(!slp2_native_bind(&bridge,&adapter,&native,mapping,2,&state,metadata,&tables,&pool,generation,0));
 for(id=0;id<20;id++){voice=id%24;assert(!slp2_native_clock(&bridge,generation,id*73));assert(!slc_step(&clock,generation,100,0));}assert(clock.in_steady&&calls>1);assert(!slc_stop(&clock,generation)&&!adapter.bound);
 }
 puts("v2 player: legacy assertions; 24 slots; same-clock idempotence; CC1 and tails; foreign reuse; persistent phase/rebind; wrap; preflight; post-native lifetime; source first/steady loop; atomic invalid admission PASS");return 0;
}
