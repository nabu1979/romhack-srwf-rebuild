#!/usr/bin/env python3
"""Exercise the actual movie adapter with native playback and clock mocks."""
import subprocess,tempfile
from pathlib import Path

def main():
 s=(Path(__file__).resolve().parents[1]/'driver/skip/f_movie_clock.c').read_text()
 replacements={'#define WORD(a) (*(volatile u32 *)(a))':'#define WORD(a) (*word(a))','#define BYTE(a) (*(volatile u8 *)(a))':'#define BYTE(a) (*byte(a))','((int(*)(void))0x802114c0u)':'native_enter','((void(*)(void))0x802114f0u)':'native_leave','((int(*)(int))0x8020f9f4u)':'native_pause','((int(*)(int))0x8020f600u)':'native_bound','((int(*)(int,int))0x8006645cu)':'native_movie','*(volatile unsigned short*)0x801ed958u':'video_frame'}
 for old,new in replacements.items():
  if old not in s:raise ValueError(old)
  s=s.replace(old,new)
 prefix='''#include <assert.h>
#include <stdint.h>
static unsigned posted,taken,ticks,sample,frame,timeouts;
static unsigned char initialized,bound,paused;
static unsigned short video_frame;
static int cookie,pause_error,resume_error,leave_calls,pause_calls,resume_calls;
static unsigned *word(unsigned a){switch(a){
case 0x8012eba4u:return &frame;case 0x8057f150u:return &posted;
case 0x8057f154u:return &taken;case 0x8057bd30u:return &ticks;
case 0x8057bd38u:return &sample;case 0x801ed95cu:return &timeouts;
default:assert(0);return 0;}}
static unsigned char *byte(unsigned a){switch(a){
case 0x8057bd4cu:return &initialized;case 0x8057bd4du:return &bound;
case 0x8057d415u:return &paused;default:assert(0);return 0;}}
static int native_enter(void){return cookie;}
static void native_leave(void){leave_calls++;}
static int native_pause(int p){if(p){pause_calls++;if(pause_error)return -4;}else{resume_calls++;if(resume_error)return -4;}paused=p;return 0;}
static int native_bound(int b){bound=b;return 0;}
static int native_movie(int id,int skip){assert(id==3&&skip==128&&!bound);posted+=900;frame+=900;video_frame=450;return -7;}
'''
 test='''int main(void){unsigned i;for(i=0;i<7;i++){
posted=100;taken=100;ticks=100;sample=73500;frame=100;initialized=1;bound=1;paused=0;cookie=1;pause_error=resume_error=leave_calls=pause_calls=resume_calls=0;
if(i==1)bound=0;
if(i==2)paused=1;
if(i==3){posted=taken=0xffffff00u;ticks=0xfffffffeu;}
if(i==4)cookie=0;
if(i==5)pause_error=1;
if(i==6)resume_error=1;
assert(f_movie_play(3,128)==-7);assert(posted==taken);assert(f_movie.active==0&&f_movie.discarded==900&&f_movie.end_frame-f_movie.start_frame==900);assert(sample==73500u+735u*900u);assert(ticks==(i==3?0xffffffffu:1000u));assert(leave_calls==(cookie==1?2:0));assert(bound==((i==1||i==5||i==6)?0:1));assert(resume_calls==((i==1||i==2||i==5)?0:1));
}return 0;}
'''
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'test.c').write_text(prefix+s+test)
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(p/'test.c'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 print('PASS: seven movie boundary cases; return/args, pause state, errors, clock wrap and exclusion')
if __name__=='__main__':main()
