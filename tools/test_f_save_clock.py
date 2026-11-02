#!/usr/bin/env python3
"""Exercise the actual adapter with mock synchronous BIOS save and clock registers."""
import subprocess,tempfile
from pathlib import Path

def main():
 repo=Path(__file__).resolve().parents[1];s=(repo/'driver/skip/f_save_clock.c').read_text()
 for old,new in [('(volatile u32*)0x8057f150u','queue'),('(volatile u32*)0x8057bd30u','status_words'),('((int(*)(void))0x8006a880u)','native_save'),('((int(*)(void))0x802114c0u)','native_enter'),('((void(*)(void))0x802114f0u)','native_leave')]:
  if s.count(old)!=1:raise ValueError(old)
  s=s.replace(old,new)
 prefix='''#include <assert.h>
#include <stdint.h>
volatile unsigned queue[3],status_words[8];
static unsigned elapsed,consumed,leave_calls;static int result,cookie;
static int native_save(void){queue[0]+=elapsed;queue[1]+=consumed;return result;}
static int native_enter(void){return cookie;}
static void native_leave(void){leave_calls++;}
'''
 test='''
int main(void){unsigned i;
 for(i=0;i<6;i++){
  queue[0]=1000;queue[1]=810;elapsed=257;consumed=0;
  status_words[0]=100;status_words[2]=73500;status_words[7]=1;
  result=0x6006;cookie=1;leave_calls=0;
  if(i==1)result=-1;
  if(i==2){queue[0]=0xfffffff0u;queue[1]=queue[0]-190;}
  if(i==3){status_words[0]=0xfffffffeu;status_words[2]=0xfffffff0u;}
  if(i==4)cookie=0;
  if(i==5)consumed=1;
  unsigned old_taken=queue[1],old_ticks=status_words[0],old_sample=status_words[2];
  assert(f_write_probe()==result);
  assert(leave_calls==(unsigned)(cookie==1));
  if(i==5){assert(queue[1]==old_taken+1&&status_words[0]==old_ticks);continue;}
  assert(queue[0]==queue[1]);
  assert(status_words[2]==old_sample+735u*447u);
  assert(status_words[0]==(i==3?0xffffffffu:old_ticks+447u));
 }
 return 0;
}
'''
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'test.c').write_text(prefix+s+test)
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(p/'test.c'),'-o',str(p/'test')],check=True)
  subprocess.run([str(p/'test')],check=True)
 print('PASS: six save-boundary cases, original return values, counter wrap, saturation, interrupt cookie and unexpected MAIN progress')
if __name__=='__main__':main()
