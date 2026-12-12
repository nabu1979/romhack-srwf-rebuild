#include "route_a_cue.h"

void ra_toggle_init(struct ra_source_toggle *t, int ss_default)
{
    t->ss_enabled = ss_default ? 1 : 0;
    t->switches = 0;
}

int ra_toggle_set(struct ra_source_toggle *t, int ss_enabled)
{
    ss_enabled = ss_enabled ? 1 : 0;
    if (t->ss_enabled == ss_enabled) return 0;
    t->ss_enabled = ss_enabled;
    t->switches++;
    return 1;
}

int ra_toggle_route_ss(const struct ra_source_toggle *t, int cue_matched)
{
    return cue_matched && t->ss_enabled;
}

void ra_override_init(struct ra_source_override *o)
{
    o->active = 0;
    o->ss_enabled = 0;
    o->enters = 0;
}

void ra_override_enter(struct ra_source_override *o, int global_ss)
{
    o->active = 1;
    o->ss_enabled = global_ss ? 1 : 0;
    o->enters++;
}

void ra_override_exit(struct ra_source_override *o)
{
    o->active = 0;
    o->ss_enabled = 0; /* discarded; next enter re-inherits global */
}

int ra_override_set(struct ra_source_override *o, int ss_enabled)
{
    ss_enabled = ss_enabled ? 1 : 0;
    if (!o->active || o->ss_enabled == ss_enabled) return 0;
    o->ss_enabled = ss_enabled;
    return 1;
}

int ra_route_ss_effective(const struct ra_source_toggle *global,
                          const struct ra_source_override *override_,
                          int cue_matched)
{
    if (!cue_matched) return 0;
    return override_->active ? override_->ss_enabled
                              : global->ss_enabled;
}

uint32_t ra_fnv1a(const uint8_t *data, uint32_t bytes)
{
    uint32_t h = 2166136261u;
    uint32_t i;
    for (i = 0; i < bytes; i++) {
        h ^= data[i];
        h *= 16777619u;
    }
    return h;
}

int ra_cue_match(const struct ra_track_cfg *cfg, unsigned count,
                 const uint8_t *seq, uint32_t seq_size)
{
    unsigned i;
    uint32_t hash = 0;
    int hashed = 0;
    if (!cfg || !seq || !seq_size) return -1;
    for (i = 0; i < count; i++) {
        if (cfg[i].seq_size != seq_size) continue;
        if (!hashed) {
            hash = ra_fnv1a(seq, seq_size);
            hashed = 1;
        }
        if (cfg[i].seq_fnv1a == hash) return (int)i;
    }
    return -1;
}

void ra_ring_poll_init(struct ra_ring_poll *p)
{
    p->last_entered = 0;
    p->lap_pending = 0;
}

unsigned ra_ring_poll_update(struct ra_ring_poll *p, unsigned entered,
                             unsigned nslots, int *rewrite_repeat)
{
    unsigned refills;
    *rewrite_repeat = 0;
    if (!nslots || entered >= nslots) return 0;
    if (p->lap_pending) {
        if (entered == 0) return 0; /* last slot or slot 0: same LSAX */
        /* Lap confirmed: the last slot and slots 0..entered-1
         * completed since the rewrite. */
        refills = entered + 1;
        p->lap_pending = 0;
    } else {
        if (entered == p->last_entered) return 0;
        refills = (entered + nslots - p->last_entered) % nslots;
        if (!refills) refills = nslots; /* full lap between samples */
    }
    p->last_entered = entered;
    if (entered == nslots - 1) {
        *rewrite_repeat = 1;
        p->lap_pending = 1;
    }
    return refills;
}
