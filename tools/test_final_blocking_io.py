#!/usr/bin/env python3
"""Run actual Final boundary C with mocked native IO and music state."""
import subprocess,tempfile
from pathlib import Path

def main():
    source=(Path(__file__).resolve().parents[1]/'driver/final/blocking_io.c').read_text()
    source='\n'.join(x for x in source.splitlines() if not x.startswith('#include'))
    start=source.index('__attribute__((naked))');end=source.index('int final_directory_silent',start)
    source=source[:start]+source[end:]
    for old,new in [('((int(*)(int,int))0x80068de4u)','native_movie'),('((int(*)(void))0x8006d460u)','native_save')]:
        assert source.count(old)==1;source=source.replace(old,new)
    prefix=r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
struct srmt_queue {uint32_t posted,taken;};
struct lpr_diagnostics {uint32_t ticks,at_sample;unsigned initialized,bound,busy,fault;};
struct sln_adapter {unsigned dummy;};
struct lp2_player {struct {unsigned paused;struct {uint32_t generation;} selected;struct sln_adapter layer;} base;};
struct srmt_queue srwf_main_ticks;
static struct lpr_diagnostics status;
static struct lp2_player player;
static int cookie=1,leaves,pause_error,resume_error,pauses,resumes,fast;
int f_native_enter(void){return cookie;}
void f_native_leave(void){leaves++;}
static const struct lpr_diagnostics *lpr_status(void){return &status;}
static const struct lp2_player *lpr_player(void){return &player;}
static unsigned srf_fast_stop(struct sln_adapter *p){assert(p==&player.base.layer);fast++;return 2;}
static int lpr_pause(int p){if(p){pauses++;if(pause_error)return -1;}else{resumes++;if(resume_error)return -1;}player.base.paused=p;return 0;}
static int lpr_set_bound(int b){status.bound=b;return 0;}
int final_directory_silent(int,int);
static int native_save(void){assert(!status.bound);assert(final_directory_silent(0,2)==8);assert(!status.bound);srwf_main_ticks.posted+=300;return -7;}
static int native_movie(int id,int skip){assert(id==3&&skip==128&&!status.bound);srwf_main_ticks.posted+=900;return 5;}
static int final_directory_native(int port,int slot){assert(port==0&&slot==2&&!status.bound);srwf_main_ticks.posted+=170;return 8;}
'''
    tests=r'''
static void reset(void){memset(&status,0,sizeof status);memset(&player,0,sizeof player);memset((void*)final_io,0,sizeof final_io);status.initialized=status.bound=1;status.ticks=100;status.at_sample=73500;player.base.selected.generation=6;srwf_main_ticks.posted=srwf_main_ticks.taken=100;cookie=1;leaves=pause_error=resume_error=pauses=resumes=fast=0;}
int main(void){
 for(unsigned i=0;i<7;i++){
  reset();if(i==1)status.bound=0;if(i==2)player.base.paused=1;
  if(i==3){srwf_main_ticks.posted=srwf_main_ticks.taken=0xffffff00u;status.ticks=0xfffffffeu;}
  if(i==4)cookie=0;if(i==5)pause_error=1;if(i==6)resume_error=1;
  assert(final_movie_play(3,128)==5);assert(!final_io[7]);assert(srwf_main_ticks.posted==srwf_main_ticks.taken);
  assert(final_io[6]==900&&status.at_sample==73500+735*900);
  assert(status.ticks==(i==3?UINT32_MAX:1000));
  assert(status.bound==!(i==1||i==5||i==6));assert(leaves==(cookie==1?2:0));
  assert(resumes==!(i==1||i==2||i==5));
 }
 reset();assert(final_save_silent()==-7);assert(final_directory_silent(0,2)==8);
 assert(fast==2&&pauses==2&&resumes==2&&!final_io[5]);assert(final_io[2]==2&&!final_io[7]);assert(srwf_main_ticks.posted==srwf_main_ticks.taken);
 reset();final_card_lease(1);assert(final_io[8]&&player.base.paused);
 final_card_lease(3);assert(pauses==1);final_card_lease(0);assert(!final_io[8]&&!player.base.paused&&resumes==1);
 final_card_lease(1);player.base.selected.generation++;final_card_lease(0);assert(resumes==1&&!final_io[8]);
 reset();player.base.paused=1;final_card_lease(1);final_card_lease(0);assert(!pauses&&!resumes&&player.base.paused);
 return 0;
}
'''
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder);(p/'test.c').write_text(prefix+source+tests)
        subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fsanitize=undefined','-fno-sanitize-recover=all',str(p/'test.c'),'-o',str(p/'test')],check=True)
        subprocess.run([str(p/'test')],check=True)
    print('PASS: native results/arguments, pause/error states, wrap, exclusion, save/directory and card generation lease')
if __name__=='__main__':main()
