/* Route A voice diagnostics (F Final / SLPS_019.24), section 43.
 *
 * Observation only: no gameplay or audio behaviour changes.
 * The native sound manager command table (0x801295b8, stride 4)
 * holds cmd13 voice play (0x80058254) at +13*4 and cmd14 voice
 * stop (0x80058388) at +14*4; both pointer slots are hooked.
 * cmd13 takes no register arguments: it reads the manager word
 * at 0x80154834 (voice index in bits 23..8, channel in bits
 * 7..0) and enqueues an XA request (queue slot state 0x83,
 * type +4 = 2, voice index +0x10, channel +0x14) through
 * 0x8005a28c.  cmd14 calls the stop body 0x8005a31c, which
 * Mute+Pause's the running XA slot only when the CD queue
 * header word at 0x8014fec8+0xc equals 1, marks it complete
 * (state 0x80) and discards every waiting voice request.
 * Resident BGM chunks enter the same queue through 0x8005a828,
 * which writes that same header+0xc value into the slot type
 * field; if it could be 2, the stop scan would mistake a
 * chunk for a voice.  This file records what actually occurs.
 *
 * Diagnostics live in route_a_diag[256..511]:
 *   256 cmd13 requests          257 cmd14 stops
 *   258 header+0xc value mask (values < 32) sampled per CD drive
 *   259 header+0xc last value   260 header+0xc other/max packed
 *   261 max simultaneous voice slots (waiting + running)
 *   262 cmd13 while a voice was running (state 0x8b/0x8c)
 *   263 cmd13 while a voice was waiting (state 0x83)
 *   264 voice completions observed by the CD-drive poll
 *   265 last voice duration (audio ticks, request to complete)
 *   266 min duration            267 max duration
 *   268 cmd14 while a voice was running
 *   269 cmd14 header+0xc == 1 count | != 1 count << 16
 *   270 resident chunk slot type mask (values < 32)
 *   271 resident chunk slot type last | type==2 count << 16
 *   272 slot state/type pairs seen, hashed into 32 bits
 *   273 cmd13 assigned a slot   274 cmd13 assigned none
 *   275 trace entry count
 *   276 resident chunk slot state mask (state & 31)
 * Trace ring at 288..511: 14 entries of 16 words.
 *   +0 tick (audio ticks)       +1 kind<<24 | index<<8 | channel
 *   +2 VM operand pointer       +3 VM depth | skip phase<<8
 *   +4 VM return stack[0]       +5 VM return stack[depth-1]
 *   +6 header state|pending<<8|(running+1)<<16|mode<<24
 *   +7 slot states 0..3 (bytes) +8 slot states 4..7
 *   +9 slot types 0..3 (bytes)  +10 slot types 4..7
 *   +11 running slot state|type<<8|voice index<<16
 *   +12 manager word raw        +13 calculations|commits<<16
 *   +14 voice running|waiting<<8|(chunk slot+1)<<16|chunk type<<24
 *   +15 assigned slot+1 (cmd13) / duration (completion) / 0
 * kind: 13 = cmd13 request, 14 = cmd14 stop, 15 = completion.
 * The snapshot is taken before the native handler runs, so the
 * queue state is the state the request arrived into.
 */
#include <stdint.h>

extern volatile uint32_t route_a_diag[];
extern int ra_cd_hw_our_slot_index(void);
/* Battle-skip state (route_a_features.c); phase is field 0. */
extern volatile struct { uint32_t phase; } ra_skip_state;

#define CD_HEADER 0x8014fec8u
#define CD_SLOTS 0x80154618u
#define CD_SLOT_BYTES 0x24u
#define MANAGER_WORD 0x80154834u
#define VM_OPERAND 0x80147900u
#define VM_DEPTH 0x80147920u
#define VM_STACK 0x8014fe80u
#define D_TICKS 7u

#define VD_BASE 256u
#define VD_TRACE 288u
#define VD_ENTRY_WORDS 16u
#define VD_ENTRIES 14u

static uint32_t rd32(uint32_t addr) { return *(volatile uint32_t *)addr; }

static uint32_t slot_word(unsigned slot, unsigned off)
{
    return rd32(CD_SLOTS + slot * CD_SLOT_BYTES + off);
}

static int voice_running_state(uint32_t state)
{
    return state == 0x8bu || state == 0x8cu;
}

/* Per-slot request bookkeeping for duration measurement. */
static uint32_t req_tick[8];
static uint32_t req_index[8];
static uint8_t prev_state[8];
static uint8_t prev_type[8];
static int poll_seen;

static void note_mode(uint32_t mode)
{
    if (mode < 32u)
        route_a_diag[VD_BASE + 2] |= 1u << mode;
    route_a_diag[VD_BASE + 3] = mode;
    if (mode >= 32u || mode > (route_a_diag[VD_BASE + 4] & 0xffffu))
        route_a_diag[VD_BASE + 4] =
            (route_a_diag[VD_BASE + 4] & 0xffff0000u) |
            (mode > 0xffffu ? 0xffffu : mode);
    if (mode >= 32u)
        route_a_diag[VD_BASE + 4] += 0x10000u;
}

static unsigned count_voices(unsigned *running, unsigned *waiting)
{
    unsigned i, total = 0;
    *running = 0;
    *waiting = 0;
    for (i = 0; i < 8; i++) {
        uint32_t state = slot_word(i, 0);
        if (slot_word(i, 4) != 2u)
            continue;
        if (voice_running_state(state)) {
            (*running)++;
            total++;
        } else if (state == 0x83u) {
            (*waiting)++;
            total++;
        }
    }
    return total;
}

static uint32_t *trace_next(void)
{
    uint32_t n = route_a_diag[VD_BASE + 19];
    route_a_diag[VD_BASE + 19] = n + 1u;
    return (uint32_t *)&route_a_diag[VD_TRACE +
        (n % VD_ENTRIES) * VD_ENTRY_WORDS];
}

static void trace_fill(uint32_t *e, unsigned kind, uint32_t index,
                       uint32_t channel)
{
    unsigned i, running, waiting;
    uint32_t depth = rd32(VM_DEPTH);
    int chunk = ra_cd_hw_our_slot_index();
    e[0] = route_a_diag[D_TICKS];
    e[1] = (kind << 24) | ((index & 0xffffu) << 8) | (channel & 0xffu);
    e[2] = rd32(VM_OPERAND);
    e[3] = (depth & 0xffu) | ((ra_skip_state.phase & 0xffu) << 8);
    e[4] = rd32(VM_STACK);
    e[5] = depth >= 1u && depth <= 16u ?
        rd32(VM_STACK + 4u * (depth - 1u)) : 0u;
    e[6] = (rd32(CD_HEADER) & 0xffu) |
           ((rd32(CD_HEADER + 4u) & 0xffu) << 8) |
           (((rd32(CD_HEADER + 8u) + 1u) & 0xffu) << 16) |
           ((rd32(CD_HEADER + 0xcu) & 0xffu) << 24);
    e[7] = e[8] = e[9] = e[10] = 0;
    for (i = 0; i < 8; i++) {
        e[7 + i / 4] |= (slot_word(i, 0) & 0xffu) << (8u * (i % 4));
        e[9 + i / 4] |= (slot_word(i, 4) & 0xffu) << (8u * (i % 4));
    }
    {
        uint32_t run = rd32(CD_HEADER + 8u);
        e[11] = run < 8u ?
            (slot_word(run, 0) & 0xffu) |
            ((slot_word(run, 4) & 0xffu) << 8) |
            ((slot_word(run, 0x10u) & 0xffffu) << 16) : 0xffffffffu;
    }
    e[12] = rd32(MANAGER_WORD);
    e[13] = (route_a_diag[244] & 0xffffu) |
            ((route_a_diag[245] & 0xffffu) << 16);
    count_voices(&running, &waiting);
    e[14] = running | (waiting << 8) |
            ((uint32_t)(chunk + 1) << 16) |
            (chunk >= 0 ? (slot_word((unsigned)chunk, 4) & 0xffu) << 24
                        : 0u);
    e[15] = 0;
}

typedef uint32_t (*native_fn)(void);

uint32_t ra_voice_cmd13(void)
{
    uint32_t word = rd32(MANAGER_WORD);
    unsigned running, waiting, total, i;
    uint32_t *e;
    uint32_t result;
    int assigned = -1;
    uint8_t before_state[8];

    route_a_diag[VD_BASE + 0]++;
    note_mode(rd32(CD_HEADER + 0xcu));
    total = count_voices(&running, &waiting);
    if (total > route_a_diag[VD_BASE + 5])
        route_a_diag[VD_BASE + 5] = total;
    if (running)
        route_a_diag[VD_BASE + 6]++;
    if (waiting)
        route_a_diag[VD_BASE + 7]++;
    for (i = 0; i < 8; i++)
        before_state[i] = (uint8_t)slot_word(i, 0);
    e = trace_next();
    trace_fill(e, 13, (word >> 8) & 0xffffu, word & 0xffu);
    result = ((native_fn)0x80058254u)();
    for (i = 0; i < 8; i++) {
        if (slot_word(i, 4) == 2u && slot_word(i, 0) == 0x83u &&
            slot_word(i, 0x10u) == ((word >> 8) & 0xffffu) &&
            before_state[i] != 0x83u) {
            assigned = (int)i;
            break;
        }
    }
    if (assigned >= 0) {
        route_a_diag[VD_BASE + 17]++;
        e[15] = (uint32_t)(assigned + 1);
        req_tick[assigned] = route_a_diag[D_TICKS];
        req_index[assigned] = (word >> 8) & 0xffffu;
    } else {
        route_a_diag[VD_BASE + 18]++;
    }
    return result;
}

uint32_t ra_voice_cmd14(void)
{
    unsigned running, waiting;
    uint32_t mode = rd32(CD_HEADER + 0xcu);
    uint32_t *e;

    route_a_diag[VD_BASE + 1]++;
    note_mode(mode);
    count_voices(&running, &waiting);
    if (running)
        route_a_diag[VD_BASE + 12]++;
    if (mode == 1u)
        route_a_diag[VD_BASE + 13] += 1u;
    else
        route_a_diag[VD_BASE + 13] += 0x10000u;
    e = trace_next();
    trace_fill(e, 14, 0, 0);
    return ((native_fn)0x80058388u)();
}

/* Called from the CD-drive entry (main context, about once per
 * frame): sample the header mode and the resident chunk slot
 * type, and watch voice slots run to completion so request-to-
 * complete durations and queueing behaviour are observable. */
void ra_voice_diag_poll(void)
{
    unsigned i;
    int chunk;

    note_mode(rd32(CD_HEADER + 0xcu));
    chunk = ra_cd_hw_our_slot_index();
    if (chunk >= 0) {
        uint32_t type = slot_word((unsigned)chunk, 4);
        uint32_t state = slot_word((unsigned)chunk, 0);
        if (state != 0x80u && state != 0x81u && state != 0x8au) {
            if ((state & 0x1fu) < 32u)
                route_a_diag[VD_BASE + 20] |= 1u << (state & 0x1fu);
            if (type < 32u)
                route_a_diag[VD_BASE + 14] |= 1u << type;
            route_a_diag[VD_BASE + 15] =
                (route_a_diag[VD_BASE + 15] & 0xffff0000u) |
                (type & 0xffffu);
            if (type == 2u)
                route_a_diag[VD_BASE + 15] += 0x10000u;
        }
    }
    for (i = 0; i < 8; i++) {
        uint32_t state = slot_word(i, 0);
        uint32_t type = slot_word(i, 4);
        route_a_diag[VD_BASE + 16] |=
            1u << (((state & 0x1fu) * 7u + (type & 0x1fu)) & 31u);
        if (poll_seen && prev_type[i] == 2u &&
            (prev_state[i] == 0x83u || voice_running_state(prev_state[i])) &&
            state == 0x80u) {
            uint32_t dur = route_a_diag[D_TICKS] - req_tick[i];
            uint32_t *e;
            route_a_diag[VD_BASE + 8]++;
            route_a_diag[VD_BASE + 9] = dur;
            if (!route_a_diag[VD_BASE + 10] ||
                dur < route_a_diag[VD_BASE + 10])
                route_a_diag[VD_BASE + 10] = dur;
            if (dur > route_a_diag[VD_BASE + 11])
                route_a_diag[VD_BASE + 11] = dur;
            e = trace_next();
            trace_fill(e, 15, req_index[i], i);
            e[15] = dur;
        }
        prev_state[i] = (uint8_t)state;
        prev_type[i] = (uint8_t)type;
    }
    poll_seen = 1;
}
