/* SAVE_CLOCK01 ABI. Suspend custom score work while native STR owns CD/MDEC.
 * Keep the native decoder, end condition, XA audio and skip button untouched. */
typedef unsigned int u32;
typedef unsigned char u8;
#define WORD(a) (*(volatile u32 *)(a))
#define BYTE(a) (*(volatile u8 *)(a))
struct MovieReceipt {
 u32 calls,active,id,start_frame,end_frame,posted_before,taken_before;
 u32 posted_after,taken_after,discarded,video_frame,timeouts;
 int result,pause_result,resume_result;
};
volatile struct MovieReceipt f_movie;
static int enter(void){return ((int(*)(void))0x802114c0u)();}
static void leave(int cookie){if(cookie==1)((void(*)(void))0x802114f0u)();}
int f_movie_play(int id,int skippable){
 int result,cookie;u32 bound=0,paused=0;
 f_movie.calls++;f_movie.active=1;f_movie.id=(u32)id;
 f_movie.start_frame=WORD(0x8012eba4u);
 f_movie.posted_before=WORD(0x8057f150u);f_movie.taken_before=WORD(0x8057f154u);
 f_movie.pause_result=f_movie.resume_result=0;
#ifndef F_MOVIE_OBSERVE_ONLY
 cookie=enter();
 bound=BYTE(0x8057bd4du);paused=BYTE(0x8057d415u);
 if(bound){
  f_movie.pause_result=((int(*)(int))0x8020f9f4u)(1);
  ((int(*)(int))0x8020f600u)(0);
 }
 leave(cookie);
#endif
 result=((int(*)(int,int))0x8006645cu)(id,skippable);
 f_movie.result=result;f_movie.end_frame=WORD(0x8012eba4u);
 f_movie.video_frame=*(volatile unsigned short*)0x801ed958u;
 f_movie.timeouts=WORD(0x801ed95cu);
 f_movie.posted_after=WORD(0x8057f150u);f_movie.taken_after=WORD(0x8057f154u);
#ifndef F_MOVIE_OBSERVE_ONLY
 cookie=enter();
 {u32 skipped=WORD(0x8057f150u)-WORD(0x8057f154u);
  WORD(0x8057f154u)+=skipped;f_movie.discarded=skipped;
  if(BYTE(0x8057bd4cu)){
   u32 ticks=WORD(0x8057bd30u);
   WORD(0x8057bd38u)+=735u*skipped;
   WORD(0x8057bd30u)=skipped>0xffffffffu-ticks?0xffffffffu:ticks+skipped;
  }
 }
 if(bound && !f_movie.pause_result){
  if(!paused)f_movie.resume_result=((int(*)(int))0x8020f9f4u)(0);
  if(!f_movie.resume_result)f_movie.resume_result=((int(*)(int))0x8020f600u)(1);
 }
 leave(cookie);
#else
 (void)cookie;(void)bound;(void)paused;
#endif
 f_movie.active=0;return result;
}
