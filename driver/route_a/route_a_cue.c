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

int ra_ss_from_config_flags(uint32_t config_flags)
{
    return (config_flags & 0x10u) ? 0 : 1;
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

int ra_refill_desynced(uint32_t now_tick, uint32_t last_hit_tick,
                       uint32_t hits, uint32_t timeout_ticks)
{
    return hits > 0 && now_tick - last_hit_tick > timeout_ticks;
}

#define RA_DESYNC_EST_MIN_X16 (8u * 16u)
#define RA_DESYNC_EST_MAX_X16 (60u * 16u)
#define RA_DESYNC_WINDOW_TICKS 90u

static uint32_t ra_desync_threshold(const struct ra_desync *d)
{
    uint32_t scaled = (d->interval_x16 >> 4) * 3u;
    return scaled > 56u ? scaled : 56u;
}

void ra_desync_init(struct ra_desync *d, uint32_t nominal_x16)
{
    d->state = RA_DESYNC_NORMAL;
    d->suspect_interval = 0;
    if (nominal_x16 < RA_DESYNC_EST_MIN_X16)
        nominal_x16 = RA_DESYNC_EST_MIN_X16;
    if (nominal_x16 > RA_DESYNC_EST_MAX_X16)
        nominal_x16 = RA_DESYNC_EST_MAX_X16;
    d->interval_x16 = nominal_x16;
}

enum ra_desync_action ra_desync_on_hit(struct ra_desync *d,
                                       uint32_t interval_ticks,
                                       uint32_t hits)
{
    uint32_t est = d->interval_x16 >> 4;
    if (d->state == RA_DESYNC_CONFIRM) {
        int rate_change =
            interval_ticks > 2u * est &&
            interval_ticks <= 60u &&
            d->suspect_interval <= 60u &&
            interval_ticks * 2u >= d->suspect_interval &&
            d->suspect_interval * 2u >= interval_ticks;
        d->state = RA_DESYNC_NORMAL;
        if (rate_change) {
            /* Two consecutive long intervals of similar
             * length: the tick runs faster against audio
             * time in this scene, no boundary was lost.
             * Adopt the measured cadence outright. */
            d->interval_x16 = interval_ticks * 16u;
            if (d->interval_x16 < RA_DESYNC_EST_MIN_X16)
                d->interval_x16 = RA_DESYNC_EST_MIN_X16;
            if (d->interval_x16 > RA_DESYNC_EST_MAX_X16)
                d->interval_x16 = RA_DESYNC_EST_MAX_X16;
            d->suspect_interval = 0;
            return RA_DESYNC_NONE;
        }
        /* Nominal or ring-lap cadence after a long interval:
         * boundaries really were collapsed by a polling
         * stop.  suspect_interval stays readable so the
         * caller can advance past the lost slots. */
        return RA_DESYNC_RESYNC;
    }
    if (d->state == RA_DESYNC_SUSPECT) {
        d->suspect_interval = interval_ticks;
        d->state = RA_DESYNC_CONFIRM;
        return RA_DESYNC_NONE;
    }
    if (hits > 1u && interval_ticks > ra_desync_threshold(d)) {
        /* The hit arrived before any gap check could run
         * (polling resumed exactly on the boundary): same
         * ambiguity, same confirmation by the next hit. */
        d->suspect_interval = interval_ticks;
        d->state = RA_DESYNC_CONFIRM;
        return RA_DESYNC_NONE;
    }
    if (interval_ticks >= 4u && interval_ticks <= 480u) {
        d->interval_x16 =
            (d->interval_x16 * 3u + interval_ticks * 16u) / 4u;
        if (d->interval_x16 < RA_DESYNC_EST_MIN_X16)
            d->interval_x16 = RA_DESYNC_EST_MIN_X16;
        if (d->interval_x16 > RA_DESYNC_EST_MAX_X16)
            d->interval_x16 = RA_DESYNC_EST_MAX_X16;
    }
    return RA_DESYNC_NONE;
}

enum ra_desync_action ra_desync_on_gap(struct ra_desync *d,
                                       uint32_t gap_ticks,
                                       uint32_t hits)
{
    uint32_t threshold;
    if (!hits) return RA_DESYNC_NONE;
    threshold = ra_desync_threshold(d);
    if (d->state == RA_DESYNC_NORMAL) {
        if (gap_ticks > threshold) d->state = RA_DESYNC_SUSPECT;
        return RA_DESYNC_NONE;
    }
    if (gap_ticks > threshold + RA_DESYNC_WINDOW_TICKS) {
        d->state = RA_DESYNC_NORMAL;
        return RA_DESYNC_RESYNC;
    }
    return RA_DESYNC_NONE;
}

unsigned ra_resync_advance_slots(uint32_t gap_ticks,
                                 uint32_t interval_x16,
                                 unsigned max_slots)
{
    uint32_t slots;
    if (!interval_x16 || !max_slots) return 0;
    slots = (gap_ticks * 16u + interval_x16 / 2u) / interval_x16;
    if (slots > max_slots) slots = max_slots;
    return (unsigned)slots;
}

uint32_t ra_refill_allowed_slots(uint32_t ticks,
                                 uint32_t interval_x16)
{
    if (!interval_x16) return 0xffffffffu;
    return (ticks * 16u) / interval_x16;
}

int ra_sensor_slot_index(uint32_t lsax, uint32_t sensor_addr,
                         uint32_t slot_bytes, uint32_t slots)
{
    uint32_t off;
    if (!slot_bytes || !slots || lsax < sensor_addr) return -1;
    off = lsax - sensor_addr;
    if (off >= slot_bytes * slots) return -1;
    return (int)(off / slot_bytes);
}

unsigned ra_sensor_wrap_fold(unsigned prev_index, int idx,
                             uint32_t slots)
{
    if (idx < 0 || !slots || prev_index >= slots) return 0;
    if ((unsigned)idx >= slots) return 0;
    return (unsigned)idx < prev_index ? (unsigned)slots : 0u;
}

enum ra_watch_decision ra_watch_decide(uint32_t snap_size,
                                       uint32_t snap_hash,
                                       uint32_t cur_size,
                                       uint32_t cur_hash,
                                       int cur_idx, int expired)
{
    if (cur_size == snap_size && cur_hash == snap_hash)
        return expired ? RA_WATCH_CLEAR : RA_WATCH_WAIT;
    return cur_idx >= 0 ? RA_WATCH_FOLLOW : RA_WATCH_CLEAR;
}
