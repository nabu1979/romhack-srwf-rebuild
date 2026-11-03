#!/usr/bin/env python3
"""Check actual card-silence C using mock native state, calls and score clock."""
import subprocess,tempfile
from pathlib import Path

def main():
 s=(Path(__file__).resolve().parents[1]/'driver/skip/f_card_silence.c').read_text()
 start=s.index('__attribute__((naked))');end=s.index('int f_directory_silent',start)
 s=s[:start]+s[end:]
 for a,b in {'#define W(a) (*(volatile u32 *)(a))':'#define W(a) (*(unsigned*)(mem+((a)&0x7fffff)))','#define B(a) (*(volatile u8 *)(a))':'#define B(a) (mem[(a)&0x7fffff])','((int(*)(void))0x802114c0u)':'native_enter','((void(*)(void))0x802114f0u)':'native_leave','((unsigned(*)(void*))0x8021ad5cu)':'fast_stop','((int(*)(int))0x8020f9f4u)':'pause_music','((int(*)(int))0x8020f600u)':'bind_music','((int(*)(void))0x805cc840u)':'native_save','((void(*)(void))0x805c0000u)':'native_gate'}.items():
  assert a in s;s=s.replace(a,b)
 prefix='''#include <assert.h>
#include <string.h>
static unsigned char mem[0x800000];
static int cookie=1,leave_calls,off_calls,pause_calls,resume_calls,dispatches,save_result;
#define MW(a) (*(unsigned*)(mem+((a)&0x7fffff)))
#define MB(a) (mem[(a)&0x7fffff])
static int native_enter(void){return cookie;}
static void native_leave(void){leave_calls++;}
static unsigned fast_stop(void *p){assert(p==(void*)0x8057c438u);off_calls++;return 3;}
static int pause_music(int p){if(p)pause_calls++;else resume_calls++;MB(0x8057d415u)=p;return 0;}
static int bind_music(int p){MB(0x8057bd4du)=p;return 0;}
static int native_save(void){assert(!MB(0x8057bd4du)&&MB(0x8057d415u));MW(0x8057f150u)+=300;return save_result;}
static int f_directory_native(int a,int b){assert(a==0&&b==2&&!MB(0x8057bd4du));MW(0x8057f150u)+=170;return 7;}
static void native_gate(void){if(MW(0x80145354u)!=1&&MW(0x80145354u)!=3)dispatches++;}
'''
 test='''int main(void){
 MB(0x8057bd4cu)=MB(0x8057bd4du)=1;MW(0x8057c120u)=6;MW(0x8057f150u)=MW(0x8057f154u)=100;save_result=0x6006;
 assert(f_save_silent()==0x6006);assert(off_calls==1&&pause_calls==1&&resume_calls==1);assert(MB(0x8057bd4du)&&!MB(0x8057d415u));assert(MW(0x8057f150u)==MW(0x8057f154u));
 save_result=-1;assert(f_save_silent()==-1);assert(f_card_silence[4]==0);
 assert(f_directory_silent(0,2)==7);assert(MW(0x8057f150u)==MW(0x8057f154u));
 MW(0x80145354u)=1;f_card_step_silent();unsigned n=pause_calls;assert(f_card_silence[6]&&MB(0x8057d415u));f_card_step_silent();assert(pause_calls==n);MW(0x80145354u)=3;f_card_step_silent();assert(pause_calls==n);MW(0x80145354u)=0;f_card_step_silent();assert(!f_card_silence[6]&&!MB(0x8057d415u)&&dispatches==1);
 MB(0x8057d415u)=1;MW(0x80145354u)=1;n=resume_calls;f_card_step_silent();MW(0x80145354u)=0;f_card_step_silent();assert(resume_calls==n&&MB(0x8057d415u));
 MB(0x8057d415u)=0;MW(0x80145354u)=1;f_card_step_silent();MW(0x8057c120u)++;MW(0x80145354u)=0;n=resume_calls;f_card_step_silent();assert(resume_calls==n&&!f_card_silence[6]);
 MB(0x8057d415u)=0;cookie=0;n=leave_calls;assert(f_save_silent()==-1);assert(leave_calls==(int)n);assert(f_card_silence[4]==0);
 return 0;}
'''
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'test.c').write_text(prefix+s+test)
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-sign-compare','-fsanitize=undefined','-fno-sanitize-recover=all',str(p/'test.c'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 print('PASS: save/error/directory, asynchronous wait, existing pause, stale generation and exclusion')
if __name__=='__main__':main()
