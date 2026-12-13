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

int ra_sc_decide(const struct ra_track_cfg *cfg, unsigned count,
                 unsigned bgm, unsigned archive, int ss_effective)
{
    unsigned i;
    if (!ss_effective || bgm >= 0x50u) return -1;
    for (i = 0; i < count; i++)
        if (cfg[i].kind == 1 && cfg[i].archive_index == archive)
            return (int)i;
    return -1;
}

uint32_t ra_mgr_dequeue_next(uint32_t head, uint32_t base,
                             uint32_t end)
{
    head += 4u;
    return head == end ? base : head;
}

int ra_sc_wait_expired(unsigned wait_frames)
{
    return wait_frames > RA_SC_WAIT_LIMIT;
}

int ra_sync_should_drive(int slot_active, unsigned driver_state,
                         unsigned pending)
{
    if (slot_active) return 1;
    return driver_state == 3u && pending == 0u;
}

uint32_t ra_fnv1a_update(uint32_t h, const uint8_t *data,
                         uint32_t bytes)
{
    uint32_t i;
    for (i = 0; i < bytes; i++) {
        h ^= data[i];
        h *= 16777619u;
    }
    return h;
}

uint32_t ra_fnv1a(const uint8_t *data, uint32_t bytes)
{
    return ra_fnv1a_update(2166136261u, data, bytes);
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

void ra_seq_scan_reset(struct ra_seq_scan *s)
{
    s->pos = 0;
    s->size = 0;
    s->hash = 2166136261u;
}

int ra_seq_scan_step(struct ra_seq_scan *s,
                     const struct ra_track_cfg *cfg, unsigned count,
                     const uint8_t *seq, uint32_t seq_size,
                     uint32_t budget)
{
    uint32_t n;
    unsigned i;
    if (!cfg || !seq || !seq_size || !budget) return -1;
    if (s->size != seq_size) {
        s->size = seq_size;
        s->pos = 0;
        s->hash = 2166136261u;
    }
    n = seq_size - s->pos;
    if (n > budget) n = budget;
    s->hash = ra_fnv1a_update(s->hash, seq + s->pos, n);
    s->pos += n;
    if (s->pos < seq_size) return -2;
    /* Cycle complete; restart for the next one. */
    s->pos = 0;
    s->size = 0;
    for (i = 0; i < count; i++) {
        if (cfg[i].seq_size == seq_size &&
            cfg[i].seq_fnv1a == s->hash)
            return (int)i;
    }
    return -1;
}

void ra_tick_sched_init(struct ra_tick_sched *s, uint32_t slot_blocks,
                        uint16_t pitch)
{
    s->slot_blocks = slot_blocks;
    s->pitch = pitch;
    s->acc = 0;
    s->ticks = 0;
    s->slots_done = 0;
}

unsigned ra_tick_sched_update(struct ra_tick_sched *s)
{
    /* Denominator: 4096 (pitch scale) * 28 samples/block *
     * slot_blocks.  Numerator per tick: pitch * 735 samples
     * (44100/60) scaled by 4096.  acc stays below
     * denom + pitch*735, well inside 32 bits at PoC geometry
     * (denom 58720256, step 3010560 at pitch 0x1000). */
    uint32_t denom = 4096u * 28u * s->slot_blocks;
    unsigned done = 0;
    if (!denom) return 0;
    s->ticks++;
    s->acc += s->pitch * 735u;
    while (s->acc >= denom) {
        s->acc -= denom;
        done++;
        s->slots_done++;
    }
    return done;
}
