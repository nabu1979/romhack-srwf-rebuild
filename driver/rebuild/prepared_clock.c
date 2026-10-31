#include "prepared_clock.h"
static int never_on(void*x,uint32_t g,uint32_t id,const struct sfl_event*e){(void)x;(void)g;(void)id;(void)e;return -1;}
static int never_control(void*x,uint32_t g,const struct sfl_event*e){(void)x;(void)g;(void)e;return -1;}
static void never_off(void*x,uint32_t g,uint32_t id){(void)x;(void)g;(void)id;}
static void never_cancel(void*x,uint32_t g){(void)x;(void)g;}
int srb_prepare(struct srb_prepared*out,const struct srb_score*s){
 struct srb_prepared next;uint32_t g;struct slc_io io={0,never_on,never_off,never_control,never_cancel};int r;
 if(!out||!s)return SLC_INVALID;
 slc_init(&next.initial);
 r=slc_start_source(&next.initial,s->first,s->steady,s->first_groups,s->first_count,s->steady_groups,s->steady_count,s->first_silent,s->first_silent_count,s->steady_silent,s->steady_silent_count,s->tempo,s->initial_note_q8,0,io,&g);
 if(r)return r;
 next.magic=SRB_PREPARED_MAGIC;*out=next;return 0;
}
int srb_start_prepared(struct slc_player*p,const struct srb_prepared*prepared,
 uint32_t initial_id,struct slc_io io,uint32_t*g){
 struct slc_player next;
 if(!p||p->magic!=SLC_MAGIC||!prepared||prepared->magic!=SRB_PREPARED_MAGIC||!g||
    !io.on||!io.off||!io.control||!io.cancel||p->generation==UINT32_MAX||initial_id<p->id||p->running||
    (p->generation&&!p->retired))return SLC_INVALID;
 next=prepared->initial;next.generation=p->generation+1;next.id=initial_id;next.io=io;
 *p=next;*g=next.generation;return 0;
}
