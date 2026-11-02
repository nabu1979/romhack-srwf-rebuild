/* Self-authored diagnostic libretro host. Only private SS source tracing.
 * Requires prepare_f_ss_boot_probe.py; no game or BIOS assets included. */
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include "libretro.h"
static const char *out; static FILE *pcm; static unsigned frame,pixel=2; static uint8_t *ram, *low, *sound;
static void logmsg(enum retro_log_level level,const char *fmt,...){va_list ap;va_start(ap,fmt);vfprintf(stderr,fmt,ap);va_end(ap);}
static bool env(unsigned cmd,void *d){switch(cmd){
case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:((struct retro_log_callback*)d)->log=logmsg;return true;
case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:*(const char**)d=out;return true;
case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:pixel=*(unsigned*)d;return pixel==1 || pixel==2;
case RETRO_ENVIRONMENT_GET_VARIABLE:{struct retro_variable*v=d;v->value=NULL;if(!strcmp(v->key,"yabause_force_hle_bios"))v->value="enabled";else if(!strcmp(v->key,"yabause_numthreads"))v->value="1";else if(!strcmp(v->key,"yabause_addon_cartridge"))v->value="none";else v->value="disabled";return true;}
case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:*(bool*)d=false;return true;
case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:*(unsigned*)d=0;return true;
case RETRO_ENVIRONMENT_SET_MEMORY_MAPS:{struct retro_memory_map*m=d;for(unsigned i=0;i<m->num_descriptors;i++){if(m->descriptors[i].start==0x6000000)ram=m->descriptors[i].ptr; if(m->descriptors[i].start==0x200000)low=m->descriptors[i].ptr; if(m->descriptors[i].start==0x5a00000)sound=m->descriptors[i].ptr;}return true;}
case RETRO_ENVIRONMENT_SET_VARIABLES:case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:return true;
default:return false;}}
static void video(const void *p,unsigned w,unsigned h,size_t pitch){if(!p||frame%120)return;char n[1024];snprintf(n,sizeof(n),"%s/frame-%05u.ppm",out,frame);FILE*f=fopen(n,"wb");fprintf(f,"P6\n%u %u\n255\n",w,h);for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){uint32_t v=pixel==1?((uint32_t*)((char*)p+y*pitch))[x]:((uint16_t*)((char*)p+y*pitch))[x];uint8_t rgb[3];if(pixel==1){rgb[0]=v>>16;rgb[1]=v>>8;rgb[2]=v;}else {rgb[0]=((v>>11)&31)*255/31;rgb[1]=((v>>5)&63)*255/63;rgb[2]=(v&31)*255/31;}fwrite(rgb,1,3,f);}fclose(f);}
static void audio1(int16_t l,int16_t r){fwrite(&l,2,1,pcm);fwrite(&r,2,1,pcm);}static size_t audio2(const int16_t*p,size_t n){return fwrite(p,4,n,pcm);}static void poll(void){}static int16_t input(unsigned p,unsigned d,unsigned i,unsigned id){return 0;}
#define FN(ret,name,args) ret(*name)args=dlsym(lib,#name)
int main(int argc,char**argv){if(argc!=5 || !strstr(argv[3],"/private/") || atoi(argv[4])<1 || atoi(argv[4])>3600)return 2;out=argv[3];void*lib=dlopen(argv[1],RTLD_NOW);if(!lib){puts(dlerror());return 3;}FN(void,retro_set_environment,(retro_environment_t));FN(void,retro_set_video_refresh,(retro_video_refresh_t));FN(void,retro_set_audio_sample,(retro_audio_sample_t));FN(void,retro_set_audio_sample_batch,(retro_audio_sample_batch_t));FN(void,retro_set_input_poll,(retro_input_poll_t));FN(void,retro_set_input_state,(retro_input_state_t));FN(void,retro_init,(void));FN(bool,retro_load_game,(const struct retro_game_info*));FN(void,retro_run,(void));FN(void,retro_get_system_av_info,(struct retro_system_av_info*));FN(void,retro_unload_game,(void));FN(void,retro_deinit,(void));
retro_set_environment(env);retro_set_video_refresh(video);retro_set_audio_sample(audio1);retro_set_audio_sample_batch(audio2);retro_set_input_poll(poll);retro_set_input_state(input);retro_init();char n[1024];snprintf(n,sizeof(n),"%s/audio.s16",out);pcm=fopen(n,"wb");if(!pcm)return 5;struct retro_game_info g={.path=argv[2]};if(!retro_load_game(&g))return 4;struct retro_system_av_info av;retro_get_system_av_info(&av);printf("AV %.9f %.1f ram=%d\n",av.timing.fps,av.timing.sample_rate,!!ram);fflush(stdout);uint8_t prev[64]={0};for(frame=0;frame<(unsigned)atoi(argv[4]);frame++){retro_run();if(frame==1266){uint8_t *ptrs[]={ram,low,sound};const char*names[]={"high","low","sound"};for(unsigned k=0;k<3;k++){if(!ptrs[k])continue;snprintf(n,sizeof(n),"%s/%s-at-pcm.bin",out,names[k]);FILE*f=fopen(n,"wb");for(unsigned j=0;j<(k==2?0x80000:0x100000);j++)fputc(ptrs[k][j^1],f);fclose(f);}}if(ram){uint8_t a[64];for(unsigned j=0;j<64;j++)a[j]=ram[(0xc05a0+j)^1];if(memcmp(a,prev,64)){printf("frame %u sound",frame);for(unsigned j=0;j<64;j++)printf("%02x",a[j]);printf("\n");memcpy(prev,a,64);}if(frame%120==0){snprintf(n,sizeof(n),"%s/highram.bin",out);FILE*f=fopen(n,"wb");for(unsigned j=0;j<0x100000;j++)fputc(ram[j^1],f);fclose(f);}}if(frame%120==0){printf("tick %u\n",frame);fflush(stdout);}}fclose(pcm);retro_unload_game();retro_deinit();return 0;}
