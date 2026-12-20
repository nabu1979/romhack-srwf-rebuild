/* Route A voice stop + Circle fast-forward + diagnostics
 * (sections 43-45; both games, addresses via RA_ADDR_*).
 *
 * Alpha-3 style behaviour: voices always play at natural
 * speed.  Holding Circle during a battle animation runs
 * extra native VM steps per frame (ra_ff_vm_step, hooked at
 * the VM step call site 0x8006a2bc; the native step
 * 0x8006ad74 executes script handlers until one returns a
 * wait code, so extra steps advance frame waits and polls
 * while native cleanup still runs in order).  Holding
 * Circle from the attack confirmation therefore fast-
 * forwards from the animation start.  Fast-forwarding sets
 * a latch for that battle; while latched, a new voice
 * request first stops the playing/waiting voices, and at
 * battle commit any animation-side voice still playing is
 * stopped.  Post-animation voices (defeat dialogue and the
 * like, requested after the merge point) are not stopped
 * at commit, and extra steps stop at the merge point.
 * Without Circle held, behaviour is exactly native.  The
 * section 43 diagnostics are retained.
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
 *   277 latch sets              278 interrupt stops (running)
 *   279 battle-end stops        280 waiting voices discarded
 *   281 self Mute+Pause (header+0xc != 1)
 *   282 chunk slots excluded    283 battles seen (calculation)
 *   284 commits seen            285 packed battle/latch/post
 *   286 post-animation voices   287 last stop tick
 * Trace ring at 288..479: 12 entries of 16 words.
 * Fast-forward counters at 480..489 (see VD_FF).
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
 * kind: 13 = cmd13 request, 14 = cmd14 stop, 15 = completion,
 * 16 = interrupt stop, 17 = battle-end stop.
 * The snapshot is taken before the native handler runs, so the
 * queue state is the state the request arrived into.
 */
#include <stdint.h>

extern volatile uint32_t route_a_diag[];
#ifdef RA_VOICE_HOST_TEST
extern uint8_t memory[];
extern int ra_voice_test_chunk_slot;
extern uint32_t ra_voice_test_native(uint32_t addr);
extern uint32_t ra_voice_test_cd_cmd(uint32_t cmd);
static int ra_cd_hw_our_slot_index(void)
{ return ra_voice_test_chunk_slot; }
static int ra_cd_hw_is_our_slot(int slot)
{ return slot >= 0 && slot == ra_voice_test_chunk_slot; }
#else
extern int ra_cd_hw_our_slot_index(void);
extern int ra_cd_hw_is_our_slot(int slot);
#endif
/* Battle-skip state (route_a_features.c); phase is field 0. */
struct RaSkipPhase { uint32_t phase; };
extern volatile struct RaSkipPhase ra_skip_state;

#ifndef RA_VOICE_HOST_TEST
#include "route_a_addresses.h"
#else
/* Host test mocks the Final addresses. */
#define RA_ADDR_CD_HEADER 0x8014fec8u
#define RA_ADDR_CD_SLOTS 0x80154618u
#define RA_ADDR_MANAGER_WORD 0x80154834u
#define RA_ADDR_VM_OPERAND 0x80147900u
#define RA_ADDR_VM_DEPTH 0x80147920u
#define RA_ADDR_VM_STACK 0x8014fe80u
#define RA_ADDR_PAD_BASE 0x80153b58u
#define RA_ADDR_NATIVE_CD_CMD 0x8010872cu
#define RA_ADDR_NATIVE_CMD13 0x80058254u
#define RA_ADDR_NATIVE_CMD14 0x80058388u
#define RA_ADDR_NATIVE_VM_STEP 0x8006ad74u
#define RA_ADDR_NATIVE_TASK_UPDATE 0x8005dc28u
#define RA_ADDR_MERGE_LO 0x80011ba0u
#define RA_ADDR_MERGE_HI 0x80011c25u
#endif
#define CD_HEADER RA_ADDR_CD_HEADER
#define CD_SLOTS RA_ADDR_CD_SLOTS
#define CD_SLOT_BYTES 0x24u
#define MANAGER_WORD RA_ADDR_MANAGER_WORD
#define VM_OPERAND RA_ADDR_VM_OPERAND
#define VM_DEPTH RA_ADDR_VM_DEPTH
#define VM_STACK RA_ADDR_VM_STACK
#define D_TICKS 7u

#define VD_BASE 256u
#define VD_TRACE 288u
#define VD_ENTRY_WORDS 16u
#define VD_ENTRIES 12u
#define VD_FF 480u /* ff frames, extra steps, battle start frame,
                     commit frame, last battle duration (frames),
                     ff battles, frame counter, early voice stops */

#ifdef RA_VOICE_HOST_TEST
static uint32_t rd32(uint32_t addr)
{ return *(volatile uint32_t *)(memory + (addr & 0x1fffffu)); }
static void wr32(uint32_t addr, uint32_t v)
{ *(volatile uint32_t *)(memory + (addr & 0x1fffffu)) = v; }
static uint16_t rd16(uint32_t addr)
{ return *(volatile uint16_t *)(memory + (addr & 0x1fffffu)); }
static void wr8(uint32_t addr, uint8_t v)
{ memory[addr & 0x1fffffu] = v; }
#else
static uint32_t rd32(uint32_t addr) { return *(volatile uint32_t *)addr; }
static void wr32(uint32_t addr, uint32_t v)
{ *(volatile uint32_t *)addr = v; }
static uint16_t rd16(uint32_t addr) { return *(volatile uint16_t *)addr; }
static void wr8(uint32_t addr, uint8_t v) { *(volatile uint8_t *)addr = v; }
#endif

typedef uint32_t (*native_fn)(void);
static uint32_t call_native(uint32_t addr)
{
#ifdef RA_VOICE_HOST_TEST
    return ra_voice_test_native(addr);
#else
    return ((native_fn)addr)();
#endif
}
/* CD command sender used by the native stop body
 * (0x8005a31c): cmd in a0, zero parameters, result byte
 * stored at CD header +0x31.  Mute = 0x0b, Pause = 0x09. */
static void cd_cmd(uint32_t cmd)
{
    uint32_t r;
#ifdef RA_VOICE_HOST_TEST
    r = ra_voice_test_cd_cmd(cmd);
#else
    if (!RA_ADDR_NATIVE_CD_CMD) return; /* F: sender unidentified */
    r = ((uint32_t (*)(uint32_t, uint32_t, uint32_t))
         RA_ADDR_NATIVE_CD_CMD)(cmd, 0, 0);
#endif
    wr8(CD_HEADER + 0x31u, (uint8_t)r);
}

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
static uint32_t req_frame[8];
static uint32_t frame_counter;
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

/* ---- Section 44: voice stop ----
 * Battle window: calculation hook (route_a_features.c) opens
 * it, commit hook closes it.  The latch is set by
 * ra_ff_vm_step whenever Circle is held inside the battle
 * window, including a confirmation press held through into
 * the animation.
 * Slot classes: 1 = requested during the animation,
 * 2 = requested after the merge point (post-animation),
 * 0 = anything else. */
#define PAD_PRESSED (RA_ADDR_PAD_BASE + 2u)
#define PAD_HELD (RA_ADDR_PAD_BASE + 4u)
#define PAD_PRESSED2 (RA_ADDR_PAD_BASE + 18u)
#define PAD_HELD2 (RA_ADDR_PAD_BASE + 20u)
#define CIRCLE_BIT 0x0020u
#define CROSS_BIT 0x0040u
/* Merge-point operand range (RA_ADDR_MERGE_*): Final
 * 0x80011ba0..0x80011c25; F is the same script range shifted
 * -0x3b, like the gate/commit operands. */
#define MERGE_LO RA_ADDR_MERGE_LO
#define MERGE_HI RA_ADDR_MERGE_HI

static int battle_active;
static int ff_latch;
static int x_latch; /* Cross: end animation (section 47) */
static int post_animation;
static int commit_seen;
static uint8_t slot_class[8];

static void voice_state_diag(void)
{
    route_a_diag[VD_BASE + 29] =
        (uint32_t)battle_active | ((uint32_t)ff_latch << 8) |
        ((uint32_t)post_animation << 16);
}

static int operand_is_post(void)
{
    uint32_t op = rd32(VM_OPERAND);
    return op >= MERGE_LO && op <= MERGE_HI;
}

/* Stop voices in the native queue.  animation_only != 0
 * stops only class-1 (animation-side) voices, for battle
 * end; otherwise every voice slot is stopped, for the
 * next-voice interrupt.  The resident BGM chunk slot is
 * always excluded, and Mute+Pause is sent directly so the
 * header+0xc == 1 condition of the native stop body does
 * not decide whether the sound actually stops.  Slot
 * completion and pending-count handling mirror the native
 * stop body 0x8005a31c.  Returns running voices stopped. */
static unsigned stop_voices(int animation_only, unsigned kind)
{
    unsigned i, stopped = 0, discarded = 0;
    uint32_t run = rd32(CD_HEADER + 8u);
    uint32_t *e = 0;

    for (i = 0; i < 8; i++) {
        uint32_t state, type;
        if (ra_cd_hw_is_our_slot((int)i)) {
            if (slot_word(i, 4) == 2u &&
                slot_word(i, 0) != 0x80u)
                route_a_diag[VD_BASE + 26]++;
            continue;
        }
        state = slot_word(i, 0);
        type = slot_word(i, 4);
        if (type != 2u)
            continue;
        if (animation_only && slot_class[i] != 1u)
            continue;
        if (voice_running_state(state) && run == i) {
            if (!e) {
                e = trace_next();
                trace_fill(e, kind, req_index[i], i);
            }
            if (rd32(CD_HEADER + 0xcu) != 1u)
                route_a_diag[VD_BASE + 25]++;
            cd_cmd(0x0bu); /* Mute */
            cd_cmd(0x09u); /* Pause */
            wr32(CD_SLOTS + i * CD_SLOT_BYTES, 0x80u);
            wr32(CD_HEADER + 4u, rd32(CD_HEADER + 4u) - 1u);
            slot_class[i] = 0;
            prev_state[i] = 0x80u;
            prev_type[i] = 2u;
            stopped++;
        } else if (state == 0x83u) {
            wr32(CD_SLOTS + i * CD_SLOT_BYTES, 0x80u);
            wr32(CD_HEADER + 4u, rd32(CD_HEADER + 4u) - 1u);
            slot_class[i] = 0;
            prev_state[i] = 0x80u;
            prev_type[i] = 2u;
            discarded++;
        }
    }
    if (stopped || discarded) {
        if (!e) {
            e = trace_next();
            trace_fill(e, kind, 0, 0);
        }
        e[15] = stopped | (discarded << 8);
        route_a_diag[VD_BASE + 24] += discarded;
        route_a_diag[VD_BASE + 31] = route_a_diag[D_TICKS];
    }
    return stopped;
}

void ra_voice_battle_calculation(void)
{
    /* TRIAL65: reset every calculation, even if a previous
     * battle never reached committed() and battle_active
     * leaked; otherwise the next battle's latches stay dead. */
    battle_active = 1;
    ff_latch = 0;
    x_latch = 0;
    post_animation = 0;
    commit_seen = 0;
    route_a_diag[VD_FF + 2] = frame_counter;
    route_a_diag[VD_BASE + 27]++;
    voice_state_diag();
}

/* Called at the first commit entry of a battle, before the
 * native commit (and before the skip display step). */
void ra_voice_battle_commit(void)
{
    if (!battle_active || commit_seen)
        return;
    commit_seen = 1;
    route_a_diag[VD_FF + 3] = frame_counter;
    route_a_diag[VD_FF + 4] =
        route_a_diag[VD_FF + 3] - route_a_diag[VD_FF + 2];
    route_a_diag[VD_BASE + 28]++;
    if (ff_latch)
        route_a_diag[VD_BASE + 23] += stop_voices(1, 17);
    voice_state_diag();
}

void ra_voice_battle_committed(void)
{
    battle_active = 0;
    ff_latch = 0;
    x_latch = 0;
    post_animation = 0;
    commit_seen = 0;
    voice_state_diag();
}

/* Circle fast-forward (section 45): hooked at the native VM
 * step call site.  One native step always runs; while Circle
 * is held inside a battle (before the merge point, not in
 * Square-skip display), up to RA_FF_EXTRA more steps run in
 * the same frame.  Each extra step re-checks the window so
 * reaching the merge point or commit stops the burst. */
#define RA_FF_EXTRA 5u
/* Section 46: the VM burst alone only compressed the
 * script's waits; the animation itself is driven by the
 * task-pool logic update 0x8005dc28 (pool at header
 * 0x801514c8 +16, 64 entries x 40 bytes; per entry it
 * decrements script timers, steps the entry script via
 * 0x80061674/0x8006170c and integrates positions; it does
 * not draw).  Its only call site is 0x8005d8c0 inside the
 * per-frame task function 0x8005d524, between the spawn
 * queue timers and the draw calls 0x8005ddcc/0x8005f05c.
 * ra_ff_task_update is hooked at that call site and, while
 * Circle is held in a battle, runs the logic update extra
 * times in the same frame so the movement itself speeds
 * up.  Spawn-queue timers and drawing still run once per
 * frame.  Voices are no longer cut at 0.25 s (the TRIAL57
 * form read as "the voices just disappear"): a voice plays
 * to its end at natural speed and the script waits for it
 * at its wait point, while everything between lines runs
 * fast.  The section 44 stops remain: a next voice request
 * or battle end still stops a playing animation voice. */
#define RA_FF_TASK_EXTRA 2u
#define RA_X_EXTRA 15u
#define RA_X_TASK_EXTRA 2u
static int x_held(void)
{
    /* TRIAL65: post_animation (merge-range operand seen)
     * must not kill Cross.  Attack->counter transitions can
     * pass the operand through the merge range mid-battle;
     * the latch then kept stopping voices while extra
     * execution ceased -- the user report "only the voice
     * stops".  Cross runs until commit. */
    return battle_active && !commit_seen &&
           ra_skip_state.phase != 3u &&
           ((rd16(PAD_HELD) | rd16(PAD_HELD2)) & CROSS_BIT);
}
static int ff_held(void)
{
    return battle_active && !commit_seen &&
           ra_skip_state.phase != 3u &&
           (x_latch || x_held() ||
            (!post_animation &&
             ((rd16(PAD_HELD) | rd16(PAD_HELD2)) & CIRCLE_BIT)));
}
void ra_ff_task_update(void)
{
    unsigned extra;
    call_native(RA_ADDR_NATIVE_TASK_UPDATE);
    if (!x_latch && x_held()) {
        x_latch = 1;
        route_a_diag[VD_FF + 10]++;
        route_a_diag[VD_FF + 11] = frame_counter;
    }
    if (!ff_held())
        return;
    route_a_diag[VD_FF + 9]++;
    for (extra = 0; extra < (x_latch ? RA_X_TASK_EXTRA : RA_FF_TASK_EXTRA); extra++) {
        if (!ff_held() || (!x_latch && operand_is_post()))
            break;
        if (x_latch && post_animation) route_a_diag[495]++;
        call_native(RA_ADDR_NATIVE_TASK_UPDATE);
        route_a_diag[VD_FF + 8]++;
    }
}
void ra_ff_vm_step(void)
{
    unsigned extra;
    frame_counter++;
    route_a_diag[VD_FF + 6] = frame_counter;
    call_native(RA_ADDR_NATIVE_VM_STEP);
    if (!x_latch && x_held()) {
        x_latch = 1;
        route_a_diag[VD_FF + 10]++;
        route_a_diag[VD_FF + 11] = frame_counter;
    }
    if (x_latch && battle_active && !commit_seen) {
        unsigned vi;
        for (vi = 0; vi < 8; vi++)
            if (slot_word(vi, 4) == 2u &&
                (slot_word(vi, 0) == 0x8bu || slot_word(vi, 0) == 0x8cu) &&
                frame_counter - req_frame[vi] >= 2u) {
                route_a_diag[VD_BASE + 22] += stop_voices(0, 16);
                break;
            }
    }
    if (!ff_held())
        return;
    if (!ff_latch) {
        ff_latch = 1;
        route_a_diag[VD_BASE + 21]++;
        route_a_diag[VD_FF + 5]++;
    }
    route_a_diag[VD_FF + 0]++;
    for (extra = 0; extra < (x_latch ? RA_X_EXTRA : RA_FF_EXTRA); extra++) {
        if (!battle_active || commit_seen ||
            (!x_latch && (post_animation || operand_is_post())))
            break;
        call_native(RA_ADDR_NATIVE_VM_STEP);
        route_a_diag[VD_FF + 1]++;
    }
    voice_state_diag();
}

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
    if (battle_active && operand_is_post() && !post_animation) {
        post_animation = 1;
        route_a_diag[494] = frame_counter;
    }
    if (battle_active && ff_latch)
        route_a_diag[VD_BASE + 22] += stop_voices(0, 16);
    result = call_native(RA_ADDR_NATIVE_CMD13);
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
        req_frame[assigned] = frame_counter;
        req_index[assigned] = (word >> 8) & 0xffffu;
        slot_class[assigned] = !battle_active ? 0 :
            (post_animation ? 2u : 1u);
        if (slot_class[assigned] == 2u)
            route_a_diag[VD_BASE + 30]++;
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
    {
        uint32_t result = call_native(RA_ADDR_NATIVE_CMD14);
        unsigned i;
        for (i = 0; i < 8; i++)
            if (slot_word(i, 0) == 0x80u)
                slot_class[i] = 0;
        return result;
    }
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
    if (battle_active) {
        if (operand_is_post() && !post_animation) {
            post_animation = 1;
            route_a_diag[494] = frame_counter;
        }
        voice_state_diag();
    }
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
            slot_class[i] = 0;
        }
        prev_state[i] = (uint8_t)state;
        prev_type[i] = (uint8_t)type;
    }
    poll_seen = 1;
}
