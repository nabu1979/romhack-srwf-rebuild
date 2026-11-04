/* Final synchronous CD/card boundaries. Preserve native results and only
 * suspend the custom score owner. Native SE, XA and STR decoding stay native. */
#include "common_runtime.h"
#include "main_ticks.h"
#include "fast_stop.h"
extern struct srmt_queue srwf_main_ticks;
extern int f_native_enter(void);
extern void f_native_leave(void);
volatile uint32_t final_io[10]; /* movie,save,dir,pause,resume,error,debt,active,lease,generation */
static uint32_t begin(int unbind) {
    uint32_t flags=0; int cookie=f_native_enter();
    const struct lpr_diagnostics *s=lpr_status();
    const struct lp2_player *p=lpr_player();
    if(s->bound && !s->busy && !s->fault) {
        flags=1u|(p->base.paused?2u:0u);
        if(!(flags&2u)) {
            srf_fast_stop((struct sln_adapter *)&p->base.layer);
            if(lpr_pause(1)) { ++final_io[5]; flags=0; }
            else ++final_io[3];
        }
        if(unbind && lpr_set_bound(0)) { ++final_io[5]; flags=0; }
    }
    if(cookie==1) f_native_leave();
    return flags;
}
static void finish(uint32_t flags,int unbind) {
    int cookie=f_native_enter();
    struct lpr_diagnostics *s=(struct lpr_diagnostics *)lpr_status();
    if(unbind) {
        uint32_t n=srwf_main_ticks.posted-srwf_main_ticks.taken;
        srwf_main_ticks.taken+=n;final_io[6]+=n;
        if(s->initialized) {
            s->at_sample+=735u*n;
            s->ticks=n>UINT32_MAX-s->ticks?UINT32_MAX:s->ticks+n;
        }
    }
    if(flags&1u) {
        int rc=0;
        if(!(flags&2u)) { rc=lpr_pause(0);if(!rc)++final_io[4]; }
        if(!rc && unbind) rc=lpr_set_bound(1);
        if(rc) ++final_io[5];
    }
    if(cookie==1) f_native_leave();
}
int final_movie_play(int id,int skippable) {
    uint32_t flags=begin(1);int rc;
    ++final_io[0];++final_io[7];
    rc=((int(*)(int,int))0x80068de4u)(id,skippable);
    finish(flags,1);--final_io[7];return rc;
}
int final_save_silent(void) {
    uint32_t flags=begin(1);int rc;
    ++final_io[1];++final_io[7];
    rc=((int(*)(void))0x8006d460u)();
    finish(flags,1);--final_io[7];return rc;
}
__attribute__((naked)) int final_directory_native(int port,int slot) {
    __asm__ volatile(".set noreorder\naddiu $sp,$sp,-64\nmove $a2,$a0\nj 0x80058dd0\nnop\n");
}
int final_directory_silent(int port,int slot) {
    uint32_t flags=begin(1);int rc;
    ++final_io[2];++final_io[7];
    rc=final_directory_native(port,slot);
    finish(flags,1);--final_io[7];return rc;
}
void final_card_lease(uint32_t state) {
    const struct lp2_player *p=lpr_player();
    if(state==1 || state==3) {
        if(!final_io[8] && begin(0)==1) {
            final_io[8]=1;final_io[9]=p->base.selected.generation;
        }
    } else if(final_io[8]) {
        if(p->base.selected.generation==final_io[9] &&
           lpr_status()->bound && p->base.paused) finish(1,0);
        final_io[8]=0;
    }
}
