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

unsigned ra_poll_slots(uint32_t pos_blocks, uint32_t *last_pos,
                       uint32_t *carry_blocks, uint32_t ring_blocks,
                       uint32_t slot_blocks)
{
    uint32_t delta, total;
    if (!ring_blocks || !slot_blocks) return 0;
    pos_blocks %= ring_blocks;
    delta = (pos_blocks + ring_blocks - (*last_pos % ring_blocks)) %
            ring_blocks;
    *last_pos = pos_blocks;
    total = *carry_blocks + delta;
    *carry_blocks = total % slot_blocks;
    return total / slot_blocks;
}

uint32_t ra_poll_offset_in_slot(uint32_t pos_blocks, uint32_t next_slot,
                                uint32_t ring_blocks, uint32_t slot_blocks)
{
    uint32_t start, offset;
    if (!ring_blocks || !slot_blocks) return slot_blocks;
    start = (next_slot * slot_blocks) % ring_blocks;
    offset = (pos_blocks % ring_blocks + ring_blocks - start) % ring_blocks;
    return offset < slot_blocks ? offset : slot_blocks;
}
