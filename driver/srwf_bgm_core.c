#include "srwf_bgm_core.h"

void bgm_init(struct bgm_core *c) {
    /* Volatile byte clearing avoids a freestanding compiler emitting memset. */
    if (c) {
        volatile unsigned char *p=(volatile unsigned char *)c;
        size_t i;
        for(i=0;i<sizeof(*c);i++) p[i]=0;
    }
}

static void release_all(struct bgm_core *c) {
    unsigned v;
    for (v=0;v<24;v++) if ((c->active & c->owned) & (1u<<v))
        c->io.off(c->io.context,v);
    c->active=0;
}

int bgm_stop(struct bgm_core *c, uint32_t generation) {
    if (!c || generation!=c->generation) return BGM_STALE;
    release_all(c); c->running=0; c->budget=0;
    return BGM_OK;
}

int bgm_start(struct bgm_core *c, const struct bgm_event *events, size_t count,
              const struct bgm_sample *samples, size_t sample_count,
              uint32_t ram_start, uint32_t ram_end, uint32_t owned,
              uint32_t ppqn, uint32_t tempo, struct bgm_backend io,
              uint32_t *generation) {
    size_t i;
    if (!c || !generation || !events || !count || !samples || !sample_count ||
        !owned || (owned & 0xff000000u) || !ppqn || ppqn>65535 ||
        !tempo || !io.on || !io.off || ram_start>=ram_end || ram_end>512u*1024u ||
        c->generation==UINT32_MAX) return BGM_INVALID;
    for (i=0;i<sample_count;i++) {
        uint32_t a=samples[i].address, n=samples[i].bytes;
        if (!n || (a&15) || (n&15) || a<ram_start || a>=ram_end ||
            n>ram_end-a) return BGM_INVALID;
    }
    for (i=0;i<count;i++) {
        const struct bgm_event *e=events+i;
        if (e->reserved || (i && e->tick<events[i-1].tick)) return BGM_INVALID;
        switch(e->op) {
        case BGM_ON: if (e->arg>=sample_count) return BGM_INVALID; break;
        case BGM_OFF: if (e->arg>65535) return BGM_INVALID; break;
        case BGM_TEMPO: if (!e->arg) return BGM_INVALID; break;
        case BGM_LOOP:
            if (e->arg>=i || events[e->arg].tick>=e->tick ||
                events[e->arg].op==BGM_END || events[e->arg].op==BGM_LOOP)
                return BGM_INVALID;
            break;
        case BGM_END: if (i+1!=count) return BGM_INVALID; break;
        default: return BGM_INVALID;
        }
    }
    if (events[count-1].op!=BGM_END && events[count-1].op!=BGM_LOOP)
        return BGM_INVALID;
    /* Validate replacement fully BEFORE stopping the current generation. */
    release_all(c);
    c->events=events; c->count=count; c->samples=samples;c->sample_count=sample_count;
    c->owned=owned;c->next=0;c->tick=0;c->tempo=tempo;c->ppqn=ppqn;c->budget=0;
    c->io=io;c->running=1;c->generation++;*generation=c->generation;
    return BGM_OK;
}

int bgm_advance(struct bgm_core *c, uint32_t generation, uint32_t us,
                unsigned event_budget) {
    uint64_t added;
    unsigned processed=0;
    if (!c || generation!=c->generation) return BGM_STALE;
    if (!c->running) return BGM_OK;
    added=(uint64_t)us*c->ppqn;
    if (UINT64_MAX-c->budget<added) return BGM_OVERFLOW;
    c->budget+=added;
    while(c->running) {
        const struct bgm_event *e;
        uint64_t wait;
        unsigned v;
        if (c->next>=c->count) return BGM_INVALID;
        e=c->events+c->next;
        wait=(uint64_t)(e->tick-c->tick)*c->tempo;
        if (c->budget<wait) return BGM_OK;
        if (processed==event_budget) return BGM_MORE;
        if (e->op==BGM_ON) {
            unsigned chosen=24;
            int result;
            /* Reusing same note identity retriggers its OWN voice only. */
            for(v=0;v<24;v++)
                if ((c->active & c->owned & (1u<<v)) && c->notes[v]==e->note) {
                    chosen=v;break;
                }
            if(chosen==24) for(v=0;v<24;v++)
                if ((c->owned & (1u<<v)) && !(c->active & (1u<<v))) {
                    chosen=v;break;
                }
            if(chosen==24) return BGM_NO_VOICE; /* no implicit stealing */
            if(c->active & (1u<<chosen)) {
                c->io.off(c->io.context,chosen);c->active&=~(1u<<chosen);
            }
            result=c->io.on(c->io.context,chosen,e->note,c->samples+e->arg);
            if(result!=BGM_OK) return result;
            c->notes[chosen]=e->note;c->active|=1u<<chosen;
        } else if(e->op==BGM_OFF) {
            for(v=0;v<24;v++) if ((c->active & c->owned & (1u<<v)) && c->notes[v]==e->arg) {
                c->io.off(c->io.context,v);c->active&=~(1u<<v);
            }
        }
        c->budget-=wait;c->tick=e->tick;c->next++;processed++;
        if(e->op==BGM_TEMPO) c->tempo=e->arg;
        else if(e->op==BGM_LOOP) { c->next=e->arg;c->tick=c->events[e->arg].tick; }
        else if(e->op==BGM_END) { release_all(c);c->running=0;c->budget=0; }
    }
    return BGM_OK;
}
