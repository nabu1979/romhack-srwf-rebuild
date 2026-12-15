/* Host test for route_a_voice_diag.c sections 44-45: voice
 * stop latch, next-voice interrupt, battle-end stop,
 * post-animation protection, resident chunk exclusion, self
 * Mute+Pause, Circle fast-forward extra VM steps. */
#include <assert.h>
#include <string.h>
#define RA_VOICE_HOST_TEST
#include "route_a_voice_diag.c"

volatile uint32_t route_a_diag[512];
volatile struct RaSkipPhase ra_skip_state;
uint8_t memory[0x200000] __attribute__((aligned(4)));
int ra_voice_test_chunk_slot = -1;
static uint32_t cd_cmds[16];
static unsigned cd_cmd_count;
static unsigned vm_step_count;
static unsigned task_update_count;

uint32_t ra_voice_test_cd_cmd(uint32_t cmd)
{
    assert(cd_cmd_count < 16);
    cd_cmds[cd_cmd_count++] = cmd;
    return 0x42;
}

/* Native cmd13 mock: assign first complete slot as waiting
 * voice.  Native cmd14 mock: complete all voice slots. */
uint32_t ra_voice_test_native(uint32_t addr)
{
    unsigned i;
    if (addr == 0x80058254u) {
        uint32_t word = rd32(MANAGER_WORD);
        for (i = 0; i < 8; i++) {
            if (slot_word(i, 0) == 0x80u) {
                wr32(CD_SLOTS + i * CD_SLOT_BYTES, 0x83u);
                wr32(CD_SLOTS + i * CD_SLOT_BYTES + 4, 2u);
                wr32(CD_SLOTS + i * CD_SLOT_BYTES + 0x10,
                     (word >> 8) & 0xffffu);
                wr32(CD_HEADER + 4u, rd32(CD_HEADER + 4u) + 1u);
                return 1;
            }
        }
        return 0;
    }
    if (addr == 0x8006ad74u) {
        vm_step_count++;
        return 0;
    }
    if (addr == 0x8005dc28u) {
        task_update_count++;
        return 0;
    }
    assert(addr == 0x80058388u);
    for (i = 0; i < 8; i++)
        if (slot_word(i, 4) == 2u && slot_word(i, 0) != 0x80u) {
            wr32(CD_SLOTS + i * CD_SLOT_BYTES, 0x80u);
            wr32(CD_HEADER + 4u, rd32(CD_HEADER + 4u) - 1u);
        }
    return 1;
}

static void setup(void)
{
    unsigned i;
    memset(memory, 0, sizeof(memory));
    memset((void *)route_a_diag, 0, sizeof(route_a_diag));
    ra_skip_state.phase = 0;
    battle_active = ff_latch = 0;
    post_animation = commit_seen = 0;
    memset(slot_class, 0, sizeof(slot_class));
    memset(prev_state, 0, sizeof(prev_state));
    memset(prev_type, 0, sizeof(prev_type));
    poll_seen = 0;
    frame_counter = 0;
    memset(req_frame, 0, sizeof(req_frame));
    cd_cmd_count = 0;
    vm_step_count = 0;
    task_update_count = 0;
    ra_voice_test_chunk_slot = -1;
    wr32(CD_HEADER + 0xcu, 1u);      /* mode */
    wr32(CD_HEADER + 8u, 0xffffffffu); /* running: none */
    for (i = 0; i < 8; i++)
        wr32(CD_SLOTS + i * CD_SLOT_BYTES, 0x80u);
    wr32(VM_OPERAND, 0x80160000u);   /* animation script */
    wr32(VM_DEPTH, 3u);
}

static void request_voice(uint32_t index)
{
    wr32(MANAGER_WORD, (13u << 24) | (index << 8) | 1u);
    ra_voice_cmd13();
}

static void make_running(unsigned slot)
{
    wr32(CD_SLOTS + slot * CD_SLOT_BYTES, 0x8cu);
    wr32(CD_HEADER + 8u, slot);
}

static void latch(void)
{
    /* Circle held in battle: fast-forward sets the latch. */
    wr32(PAD_HELD, CIRCLE_BIT);
    ra_ff_vm_step();
    wr32(PAD_HELD, 0);
    assert(ff_latch);
}

int main(void)
{
    /* No latch: next voice does not stop the playing one. */
    setup();
    ra_voice_battle_calculation();
    request_voice(10);
    make_running(0);
    request_voice(11);
    assert(slot_word(0, 0) == 0x8cu);
    assert(slot_word(1, 0) == 0x83u);
    assert(cd_cmd_count == 0);
    assert(rd32(CD_HEADER + 4u) == 2u);

    /* No Circle: one native VM step, no latch.  Circle held
     * from the confirmation into the battle fast-forwards
     * from the start and latches. */
    setup();
    ra_voice_battle_calculation();
    ra_ff_vm_step();
    assert(vm_step_count == 1u && !ff_latch);
    wr32(PAD_HELD, CIRCLE_BIT);
    ra_ff_vm_step();
    assert(vm_step_count == 1u + 1u + RA_FF_EXTRA);
    assert(ff_latch);
    assert(route_a_diag[VD_BASE + 21] == 1u);
    assert(route_a_diag[VD_FF + 0] == 1u);
    assert(route_a_diag[VD_FF + 1] == RA_FF_EXTRA);
    /* Released: back to one step, latch stays for the battle. */
    wr32(PAD_HELD, 0);
    ra_ff_vm_step();
    assert(vm_step_count == 2u + RA_FF_EXTRA + 1u);
    assert(ff_latch);
    /* Post-animation: no extra steps even with Circle held. */
    wr32(VM_OPERAND, 0x80011bb0u);
    ra_voice_diag_poll();
    assert(post_animation);
    wr32(PAD_HELD, CIRCLE_BIT);
    ra_ff_vm_step();
    assert(vm_step_count == 3u + RA_FF_EXTRA + 1u);
    /* No voice cut: held Circle never stops a playing
     * animation voice by itself; it plays to its end and
     * the script waits.  The task logic update repeats
     * while Circle is held in battle, once otherwise. */
    setup();
    ra_voice_battle_calculation();
    request_voice(10);
    make_running(0);
    wr32(PAD_HELD, CIRCLE_BIT);
    {
        unsigned f;
        for (f = 0; f < 60u; f++)
            ra_ff_vm_step();
        assert(slot_word(0, 0) == 0x8cu);
        assert(cd_cmd_count == 0u);
    }
    ra_ff_task_update();
    assert(task_update_count == 1u + RA_FF_TASK_EXTRA);
    assert(route_a_diag[VD_FF + 8] == RA_FF_TASK_EXTRA);
    assert(route_a_diag[VD_FF + 9] == 1u);
    wr32(PAD_HELD, 0);
    ra_ff_task_update();
    assert(task_update_count == 2u + RA_FF_TASK_EXTRA);

    /* Outside a battle: no extra steps. */
    setup();
    wr32(PAD_HELD, CIRCLE_BIT);
    ra_ff_vm_step();
    assert(vm_step_count == 1u && !ff_latch);

    /* Latched interrupt: running + waiting voices stop, the
     * resident chunk slot (even if typed as voice) and the
     * new request survive. */
    setup();
    ra_voice_battle_calculation();
    request_voice(10);
    make_running(0);
    request_voice(11);               /* waiting, class 1 */
    wr32(CD_SLOTS + 2 * CD_SLOT_BYTES, 0x83u);
    wr32(CD_SLOTS + 2 * CD_SLOT_BYTES + 4, 2u); /* chunk as voice */
    wr32(CD_HEADER + 4u, rd32(CD_HEADER + 4u) + 1u);
    ra_voice_test_chunk_slot = 2;
    latch();
    request_voice(12);
    /* Slot 0 was stopped, then reused by the new request. */
    assert(slot_word(0, 0) == 0x83u);
    assert(slot_word(0, 0x10) == 12u);
    assert(slot_word(1, 0) == 0x80u);  /* discarded */
    assert(slot_word(2, 0) == 0x83u);  /* chunk excluded */
    assert(cd_cmd_count == 2);
    assert(cd_cmds[0] == 0x0bu && cd_cmds[1] == 0x09u);
    assert(route_a_diag[VD_BASE + 22] == 1u); /* interrupt stops */
    assert(route_a_diag[VD_BASE + 24] == 1u); /* discarded */
    assert(route_a_diag[VD_BASE + 26] == 1u); /* chunk excluded */
    /* New voice was assigned a slot and is waiting. */
    assert(rd32(CD_HEADER + 4u) == 2u); /* chunk + new voice */

    /* Battle end: animation voice stops, post-animation
     * (defeat) voice does not. */
    setup();
    ra_voice_battle_calculation();
    request_voice(20);
    make_running(0);
    latch();
    wr32(VM_OPERAND, 0x80011bb0u);   /* merge point */
    ra_voice_diag_poll();
    assert(post_animation);
    /* Defeat voice requested after merge, waiting behind the
     * animation voice; commit must stop only the animation
     * one.  (No interrupt here: request without latch would
     * be the normal path; drop the latch to model a request
     * that arrived before latching.) */
    ff_latch = 0;
    request_voice(21);
    assert(slot_class[1] == 2u);
    ff_latch = 1;
    ra_voice_battle_commit();
    assert(slot_word(0, 0) == 0x80u);
    assert(slot_word(1, 0) == 0x83u);
    assert(route_a_diag[VD_BASE + 23] == 1u);
    ra_voice_battle_committed();
    assert(!battle_active && !ff_latch);

    /* Battle end without latch: nothing stops. */
    setup();
    ra_voice_battle_calculation();
    request_voice(30);
    make_running(0);
    ra_voice_battle_commit();
    assert(slot_word(0, 0) == 0x8cu);
    assert(cd_cmd_count == 0);

    /* header+0xc != 1: self Mute+Pause still sent. */
    setup();
    ra_voice_battle_calculation();
    request_voice(40);
    make_running(0);
    latch();
    wr32(CD_HEADER + 0xcu, 7u);
    request_voice(41);
    assert(slot_word(0, 0x10) == 41u); /* stopped, slot reused */
    assert(cd_cmd_count == 2);
    assert(route_a_diag[VD_BASE + 25] == 1u);

    /* Outside a battle, latch state never stops voices. */
    setup();
    request_voice(50);
    make_running(0);
    ff_latch = 1;
    request_voice(51);
    assert(slot_word(0, 0) == 0x8cu);
    assert(cd_cmd_count == 0);

    return 0;
}
