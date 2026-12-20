#!/usr/bin/env python3
"""Route A target definitions: F Final (default) and F (main game).

Single source for the resident/boot/media builders.  Final values are
the ones the TRIAL69 build used.  F values come from
manifests/route-a-f-addresses-20261220.json (static identification,
2026-12-20) plus the Volume/Stop/Close call sites, which were
identified by normalized instruction-context matching against the
Final sites (unique 40/40 or 36+/40 matches; see
docs/F_STREAMING_PORT.md).  Every hook carries a pinned preimage word;
the boot builder verifies each against the pinned EXE before
patching, so a wrong address fails the build instead of the game.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _jal(target):
    return 0x0C000000 | ((target >> 2) & 0x3FFFFFF)


# Address keys shared by the resident C/asm (emitted as RA_ADDR_*
# defines into the generated route_a_config.h) and the builders.
FINAL_ADDR = dict(
    gp=0x80147684,
    seq_ctx_table=0x8015B0F8,
    control=0x80154828,
    voice_records=0x801500B8,
    voice_count=0x801545E8,
    reserved_mask=0x8012F9FC,
    kon_shadow=0x8014F500,
    kof_shadow=0x8015BC08,
    eon_shadow=0x8014F54A,
    non_shadow=0x8014FE7C,
    card_state=0x80147834,
    config_flags=0x8019BA68,
    manager_mono_byte=0x80154961,
    driver_mono_flag=0x8015190C,
    soundtest_selection=0x80154DBE,
    pad_base=0x80153B58,
    cd_header=0x8014FEC8,
    cd_slots=0x80154618,
    file_name_table=0x801296BC,
    file_ram_table=0x8012963C,
    vm_operand=0x80147900,
    vm_depth=0x80147920,
    vm_stack=0x8014FE80,
    manager_word=0x80154834,
    tick_unlock=0x80153B84,
    native_enter=0x801144D0,
    native_leave=0x801144E0,
    native_play=0x800FECCC,
    native_stop=0x801006BC,
    native_close=0x800FC0D8,
    native_pause=0x800FEC78,
    native_resume=0x800FEE88,
    native_crescendo=0x800FC390,
    native_decrescendo=0x800FC1CC,
    native_volume=0x80100C2C,
    native_all_key_off=0x80100FEC,
    native_spu_malloc=0x801069FC,
    native_spu_free=0x801065DC,
    native_movie=0x80068DE4,
    native_save=0x8006D460,
    native_sys_load=0x8006D29C,
    native_sys_expand=0x8006D810,
    # SYS file layout (expand handler 0x8006d810): marker byte
    # and config flags word offsets in the 0x801c0000 load
    # buffer.  F layout is shifted (expand 0x8006ab10).
    sys_marker_off=0x2028,
    sys_flags_off=0x202C,
    native_flush=0x80102AEC,
    native_cd_queue=0x8005A828,
    native_cd_slot_done=0x8005C520,
    native_enqueue=0x80056B0C,
    native_cd_cmd=0x8010872C,
    native_cmd13=0x80058254,
    native_cmd14=0x80058388,
    native_vm_step=0x8006AD74,
    merge_lo=0x80011BA0,
    merge_hi=0x80011C25,
    native_task_update=0x8005DC28,
    directory_resume=0x80058DD0,
    cd_driver_resume=0x8005C204,
    sync_read_resume=0x8005A6B0,
    input_resume=0x800560C4,
    sound_select_resume=0x800BA708,
    options_resume=0x800B9710,
    tick_resume=0x800FF9DC,
)


def _f_addr():
    manifest = json.loads(
        (REPO / "manifests/route-a-f-addresses-20261220.json").read_text())
    c = {k: int(v, 16) for k, v in manifest["confirmed"].items()
         if isinstance(v, str)}
    cand = {k: int(v, 16) for k, v in manifest["candidates"].items()}
    return dict(
        gp=c["gp"],
        seq_ctx_table=c["seq_context_table"],
        control=c["control_block"],
        voice_records=c["voice_records"],
        voice_count=c["voice_count"],
        reserved_mask=c["reserved_mask"],
        kon_shadow=c["kon_shadow"],
        kof_shadow=c["kof_shadow"],
        # Candidates (positional correspondence in Flush); runtime
        # confirmation pending.  Clearing a wrong shadow word only
        # clears our two voice bits there, same as Final.
        eon_shadow=cand["eon_shadow"],
        non_shadow=cand["non_shadow"],
        card_state=c["card_state"],
        config_flags=c["config_flags"],
        manager_mono_byte=c["manager_mono_byte"],
        driver_mono_flag=c["driver_mono_flag"],
        soundtest_selection=c["soundtest_selection"],
        # manifest pad_held/pad_edge are the battle pad words
        # (base+20/base+18); the prologue pad words are
        # base+4/base+2, as in Final.  Verified at runtime
        # 2026-12-20: base+20 from the old derivation read a
        # constant table (0xfffb), latching circle/cross FF
        # in every F battle.
        pad_base=c["pad_held"] - 20,
        cd_header=c["cd_queue_header"],
        cd_slots=c["cd_queue_slots"],
        file_name_table=c["file_name_table"],
        file_ram_table=c["file_ram_table"],
        vm_operand=c["vm_operand"],
        vm_depth=c["vm_depth"],
        vm_stack=c["vm_stack"],
        manager_word=c["manager_word"],
        # Tick-tail displaced unlock: lui $at,0x8015 /
        # sw $zero,0x01ec($at) at 0x800fabb0 (verified in EXE).
        tick_unlock=0x801501EC,
        native_enter=c["native_enter"],
        native_leave=c["native_leave"],
        native_play=c["native_play"],
        native_stop=c["native_stop"],
        native_close=c["native_close"],
        native_pause=c["native_pause"],
        native_resume=c["native_resume"],
        native_crescendo=c["native_crescendo"],
        native_decrescendo=c["native_decrescendo"],
        native_volume=c["native_volume"],
        native_all_key_off=c["native_all_key_off"],
        native_spu_malloc=c["native_spu_malloc"],
        native_spu_free=c["native_spu_free"],
        native_movie=c["native_movie"],
        native_save=c["save_handler"],
        native_sys_load=c["sys_load_handler"],
        native_sys_expand=c["sys_expand_handler"],
        sys_marker_off=0x0218,
        sys_flags_off=0x021C,
        native_flush=c["native_flush"],
        native_cd_queue=c["cd_queue_api"],
        native_cd_slot_done=c["cd_poll"],
        native_enqueue=c["manager_enqueue"],
        # CD command sender (voice-stop path): the F voice stop
        # body 0x80057984 calls it at +0x68/+0x80, the same
        # relative sites as Final's 0x8010872c calls in
        # 0x8005a31c (Mute/Pause); library offset -0x4e24.
        native_cd_cmd=0x80103908,
        # Battle merge-point operand range: Final range shifted
        # by -0x3b, the same shift as the gate/commit/commit-
        # stack operands between the games; the script bytes
        # match 125/133 (differences are embedded operands).
        merge_lo=0x80011BA0 - 0x3B,
        merge_hi=0x80011C25 - 0x3B,
        native_cmd13=c["manager_cmd13_voice_play"],
        native_cmd14=c["manager_cmd14_voice_stop"],
        native_vm_step=c["native_vm_step"],
        native_task_update=c["native_task_update"],
        directory_resume=c["directory_entry"] + 8,
        cd_driver_resume=c["cd_driver"] + 4,
        sync_read_resume=c["cd_sync_read"] + 4,
        input_resume=c["input_update"] + 4,
        sound_select_resume=c["sound_select_generate"] + 4,
        options_resume=c["options_generate"] + 4,
        tick_resume=c["tick_tail"] + 8,
    )


# Battle-skip / portrait / prologue constants for
# driver/route_a/route_a_features.c: name -> (Final, F).  Final
# values are the TRIAL69 literals; F values are the old F build's
# (driver/skip/f_skip_probe.c, f_skip_display.c, f_portrait.c,
# f_prologue.c, verified there through BATTLE_SKIP06).  The
# resident builder emits them as RA_FEAT_* defines; the C file
# carries the Final values as #ifndef defaults for its host test,
# and tools/test_route_a_targets.py checks the two agree.
FEATURE_CONSTANTS = {
    "VM_OPERAND": (0x80147900, 0x80145410),
    "VM_DEPTH": (0x80147920, 0x80145418),
    "VM_STACK": (0x8014FE80, 0x801479C8),
    "COMMIT_STACK_VALUE": (0x80011BC6, 0x80011B8B),
    "POOL": (0x801862E8, 0x801862E8),
    "HEADER": (0x801514C8, 0x801468F0),
    "SIGNAL": (0x801516CC, 0x80146AF4),
    "QUEUE": (0x801516D0, 0x80146AF8),
    "QCOUNT": (0x801518D0, 0x80146CF8),
    "CALLBACK": (0x80159FDC, 0x80147844),
    "CALLBACK_VALUE": (0x8005D524, 0x8005AE18),
    # Display leases (address; sizes are in the C table).
    # LEASE4 is VM_OPERAND in both games.
    "LEASE0": (0x80154DE0, 0x8014E870),
    "LEASE1": (0x80147954, 0x80145546),
    "LEASE2": (0x801479F0, 0x8014554C),
    "LEASE3": (0x80147840, 0x80145360),
    "LEASE5": (0x8015585A, 0x8014FCDA),
    "LEASE6": (0x80147934, 0x80145545),
    "LEASE7": (0x801479B8, 0x80145548),
    "LEASE8": (0x80147AA0, 0x80145554),
    # MAP_EFF script ranges (HP bar / damage) as offsets.
    "SCRIPT_HP_LO": (0x12DC, 0x12BA),
    "SCRIPT_HP_HI": (0x1392, 0x1370),
    "SCRIPT_DMG_LO": (0x1553, 0x1521),
    "SCRIPT_DMG_HI": (0x15F5, 0x15C3),
    "PREFLIGHT_PTR": (0x801476B8, 0x801451C0),
    "PREFLIGHT_FLAG": (0x80155030, 0x8014F4B0),
    "TABLE_PTR": (0x801476BC, 0x801451C4),
    "UNITS_PTR": (0x801476C8, 0x801451D0),
    "SPECIAL": (0x80147A35, 0x801453ED),
    "SPECIAL_PRE": (0x80147A34, 0x801453EC),
    "ACTORS": (0x80147980, 0x801453B0),
    "SUBSTITUTE_FN": (0x80083758, 0x8008077C),
    "RESULTS": (0x80147A90, 0x80145400),
    "ENQUEUE_FN": (0x80060964, 0x8005E258),
    "PALETTE_LOOKUP_FN": (0x8006130C, 0x8005EC00),
    "PALETTE_WRITE_FN": (0x80060EFC, 0x8005E7F0),
    # MISS descriptor passes: Final pass0 = color 230 at
    # offset 0, pass1 = 231 at offset 1 (foreground first in
    # OT order); F is the reverse pairing.
    "MISS_C0": (230, 231),
    "MISS_C1": (231, 230),
    "MISS_O0": (0, 1),
    "MISS_O1": (1, 0),
    "POOL_INIT_FN": (0x80060540, 0x8005DE34),
    "DISPLAY_START_FN": (0x8005C7DC, 0x8005A0D0),
    "DRAW_SYNC_FN": (0x8010E49C, 0x80109678),
    "DISPLAY_END_FN": (0x8005C800, 0x8005A0F4),
    "PLAYER_NATIVE": (0x8006C68C, 0x80069BC4),
    "PLAYER_OPERAND": (0x80011B0F, 0x80011AC3),
    "PLAYER_PREFIX_MOVED": (0x80010FF3, 0x80010F58),
    "PLAYER_PREFIX_STILL": (0x800110DB, 0x80011040),
    "PROMPT_WORD": (0x801479F4, 0x80145498),
    "PAD_HELD": (0x80153B6C, 0x8014564C),
    "PAD_EDGE": (0x80153B6A, 0x8014564A),
    "ENEMY_NATIVE": (0x8006B96C, 0x80068EA4),
    "ENEMY_OPERAND": (0x80011A9A, 0x80011A4E),
    "ENEMY_STACK_VALUE": (0x80017140, 0x800174AD),
    "ENEMY_KIND": (0x80147AB4, 0x801454A2),
    "ENEMY_MENU": (0x801544EB, 0x8014A3D3),
    "CONDITION_NATIVE": (0x800C4B30, 0x800C1354),
    "GATE_OPERAND": (0x80011B8E, 0x80011B53),
    "GATE_CLEAR_WORD": (0x80154824, 0x8014771C),
    "CALC_NATIVE": (0x800972AC, 0x800940D8),
    "COMMIT_NATIVE": (0x8009897C, 0x800957A8),
    "COMMIT_OPERAND": (0x80011C22, 0x80011BE7),
    "PORTRAIT_REQUEST_RESUME": (0x80076104, 0x80073158),
    "PORTRAIT_SHOW_FN": (0x80072D60, 0x8006FDB4),
    "PORTRAIT_FLAGS": (0x80147974, 0x801454A8),
    "PORTRAIT_FINISH_NATIVE": (0x8006CB58, 0x8006A090),
    "PROLOGUE_NATIVE": (0x800F5754, 0x800F0BD0),
    "PROLOGUE_PTR": (0x801479EC, 0x80145618),
    "PROLOGUE_OPERAND": (0x80191F9E, 0x80191ABF),
    "PROLOGUE_MARKER": (0x8016A651, 0x8016A40B),
    "PROLOGUE_PAD_HELD": (0x80153B5C, 0x8014563C),
    "PROLOGUE_PAD_EDGE": (0x80153B5A, 0x8014563A),
    "PROLOGUE_SLOT_PTR": (0x801479E0, 0x80145614),
    "PROLOGUE_FN1": (0x800F5C58, 0x800F104C),
    "PROLOGUE_FN2": (0x800F5634, 0x800F0AB0),
    "PROLOGUE_FN3": (0x800F4FE8, 0x800F0464),
    "PROLOGUE_FN4": (0x800F53D8, 0x800F0854),
}


def feature_defines(target_name):
    """RA_FEAT_* lines for the generated features config."""
    idx = 0 if target_name == "final" else 1
    lines = [f"/* Feature constants: {target_name} "
             "(tools/route_a_targets.py). */"]
    for key, values in FEATURE_CONSTANTS.items():
        lines.append(f"#define RA_FEAT_{key} 0x{values[idx]:08x}u")
    return lines


# Hook sites: (address, preimage, symbol-or-replacement, kind).
# kind: call/jump (jal/j to resident symbol), pointer (slot :=
# symbol), zero, word (literal replacement in third field).
def _core_hooks(t):
    a = t["addr"]
    s = t["sites"]
    hooks = [
        (s["play"], _jal(a["native_play"]), "ra_play", "call"),
        (s["all_key_off"], _jal(a["native_all_key_off"]),
         "ra_all_key_off", "call"),
        (s["pause"], _jal(a["native_pause"]), "ra_pause", "call"),
        (s["resume"], _jal(a["native_resume"]), "ra_resume", "call"),
    ]
    hooks += [(site, _jal(a["native_volume"]), "ra_volume", "call")
              for site in s["volume"]]
    hooks += [(site, _jal(a["native_stop"]), "ra_stop", "call")
              for site in s["stop"]]
    hooks += [(site, _jal(a["native_close"]), "ra_close", "call")
              for site in s["close"]]
    hooks += [
        (s["flush"], _jal(a["native_flush"]), "ra_flush_wrapper", "call"),
        (s["tick_tail"], 0x3C018015, "ra_tick_tail", "jump"),
        (s["tick_tail"] + 4, t["tick_tail_word2"], None, "zero"),
        (s["movie"], _jal(a["native_movie"]), "ra_movie_play", "call"),
        (s["directory"], 0x27BDFFC0, "ra_directory_silent", "jump"),
        (s["directory"] + 4, 0x00803021, None, "zero"),
        (s["save_slot"], a["native_save"], "ra_save_silent", "pointer"),
        (s["sync_read"], 0x27BDFFD8, "ra_sync_read", "jump"),
        # Native CD data-read step cap 0x1400 -> 0x4000 (TRIAL04).
        (s["cd_step_cap_compare"], 0x2C621400, 0x2C624000, "word"),
        (s["cd_step_cap_load"], 0x24101400, 0x24104000, "word"),
        (s["cd_driver"], 0x27BDFF88, "ra_cd_driver", "jump"),
        (s["fade_out"], _jal(a["native_crescendo"]), "ra_fade_out",
         "call"),
        (s["fade_in"], _jal(a["native_decrescendo"]), "ra_fade_in",
         "call"),
        (s["fade_in_resume"], _jal(a["native_resume"]), "ra_resume",
         "call"),
        # Options "sound" SS/PS value strings (section 32): three
        # aligned word patches; preimages differ per target only in
        # address, the bytes are identical (verified for F).
        (s["ss_ps_words"][0], 0xBDD1FF23, 0x2828FF23, "word"),
        (s["ss_ps_words"][1], 0xB5A8DAD8, 0x28250000, "word"),
        (s["ss_ps_words"][2], 0xEEFF99DB, 0xEEFF0000, "word"),
        # Stereo fixed: mono setter writes 0 (section 32).
        (s["mono_setter"], 0x24020001, 0x24020000, "word"),
        (s["sound_select"], 0x27BDFFE0, "ra_sound_select_enter",
         "jump"),
        (s["options"], 0x27BDFFB8, "ra_options_enter", "jump"),
        (s["input"], 0x27BDFFE8, "ra_input_update", "jump"),
    ]
    return hooks


def _feature_hooks(t):
    """Battle skip / portrait / prologue / voice / ff hooks.

    The resident feature code resolves every native address and
    VM operand value through FEATURE_CONSTANTS / RA_ADDR_*, so
    the same hook set connects on both games.
    """
    s = t["sites"]
    return [
        (s["skip_player_slot"], s["skip_player_native"], "ra_skip_player",
         "pointer"),
        (s["skip_enemy_slot"], s["skip_enemy_native"], "ra_skip_enemy",
         "pointer"),
        (s["skip_condition_slot"], s["skip_condition_native"],
         "ra_skip_condition", "pointer"),
        (s["skip_calculation_slot"], s["skip_calculation_native"],
         "ra_skip_calculation", "pointer"),
        (s["skip_commit_slot"], s["skip_commit_native"], "ra_skip_commit",
         "pointer"),
        (s["portrait_request"], 0x27BDFFC8, "ra_portrait_request",
         "jump"),
        (s["portrait_request"] + 4, 0xAFB00018, None, "zero"),
        (s["portrait_finish_slot"], s["portrait_finish_native"],
         "ra_portrait_finish", "pointer"),
        (s["prologue"], _jal(s["prologue_native"]), "ra_prologue_update",
         "call"),
        (s["cmd13_slot"], t["addr"]["native_cmd13"], "ra_voice_cmd13",
         "pointer"),
        (s["cmd14_slot"], t["addr"]["native_cmd14"], "ra_voice_cmd14",
         "pointer"),
        (s["ff_vm_step"], _jal(t["addr"]["native_vm_step"]),
         "ra_ff_vm_step", "call"),
        (s["ff_task_update"], _jal(t["addr"]["native_task_update"]),
         "ra_ff_task_update", "call"),
    ] + _soundselect_hooks(t)


def _soundselect_hooks(t):
    """F sound-test 57 items (56 tracks + fanfare).

    The native 53-entry cue/label table at 0x8012ca74 is
    replaced by a resident copy extended with the four cues the
    native menu lacks (37/48/61 = archives 33/44/67, the three
    converted tracks outside the native menu, and 78 = archive
    68, the title fanfare, native playback by specification).
    Unconverted archives 55/56/57 (cues 66/67/68) stay hidden,
    as in the old F build's final 57-item form.  Three lui/addiu
    pairs load the table address (the first loads table+1, the
    label bytes); a label call is redirected so the extra
    labels 240..246 resolve to authored "033".."068" strings.
    Kinds hi/lo: replacement keeps the preimage opcode/register
    and takes the immediate from symbol+addend (hi is the
    sign-adjusted high half).  Final's menu already lists all
    62 tracks, so it has no such hooks.
    """
    if t["name"] != "f":
        return []
    table = ("ra_soundselect_table", 0)
    table1 = ("ra_soundselect_table", 1)
    return [
        (0x800E387C, 0x3C038013, table1, "hi"),
        (0x800E3884, 0x2463CA75, table1, "lo"),
        (0x800E3894, _jal(0x8006805C), "ra_soundselect_label",
         "call"),
        (0x800E3958, 0x3C038013, table, "hi"),
        (0x800E395C, 0x2471CA74, table, "lo"),
        (0x800E3A5C, 0x3C028013, table, "hi"),
        (0x800E3A60, 0x2442CA74, table, "lo"),
    ]


TARGETS = {
    "final": dict(
        name="final",
        addr=FINAL_ADDR,
        exe_sha="94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc",
        exe_name="SLPS_019.24",
        archive_sha="e052a1a0b93233246f36c387af52ea8d7820942123337ec1f4fcceeb6126361f",
        archive_paired=False,
        tick_tail_word2=0xAC203B84,
        sites=dict(
            play=0x800573E0, all_key_off=0x800573B0,
            pause=0x80057574, resume=0x8005755C,
            volume=[0x80056A38, 0x80056E74, 0x800573A8, 0x80057484,
                    0x80057698],
            stop=[0x80056A44, 0x80056E80, 0x800576A4],
            close=[0x80056A50, 0x80056E8C, 0x800576B0],
            flush=0x800FF7E0, tick_tail=0x800FF9D4,
            movie=0x800FAF34, directory=0x80058DC8,
            save_slot=0x8012A484, sync_read=0x8005A6AC,
            cd_step_cap_compare=0x8005B1A4, cd_step_cap_load=0x8005B1AC,
            cd_driver=0x8005C200,
            fade_out=0x80057760, fade_in=0x80057870,
            fade_in_resume=0x80057840,
            ss_ps_words=[0x8001F174, 0x8001F178, 0x8001F17C],
            mono_setter=0x8010650C,
            sound_select=0x800BA704, options=0x800B970C,
            input=0x800560C0,
            skip_player_slot=0x8012A44C, skip_player_native=0x8006C68C,
            skip_enemy_slot=0x8012A424, skip_enemy_native=0x8006B96C,
            skip_condition_slot=0x8012E6F4,
            skip_condition_native=0x800C4B30,
            skip_calculation_slot=0x8012E2CC,
            skip_calculation_native=0x800972AC,
            skip_commit_slot=0x8012E2D0, skip_commit_native=0x8009897C,
            portrait_request=0x800760FC,
            portrait_finish_slot=0x8012A454,
            portrait_finish_native=0x8006CB58,
            prologue=0x800F4A64, prologue_native=0x800F5754,
            cmd13_slot=0x801295EC, cmd14_slot=0x801295F0,
            ff_vm_step=0x8006A2BC, ff_task_update=0x8005D8C0,
        ),
        media=dict(
            raw_sha="1bc6719328bee1e60b0b477edf6535a6a936e068ebb0007f90f21b4c64057a3e",
            total_sectors=237150, cut=223500, null_da=223650,
            cnf_from=b"SLPS_019.24", boot_name=b"SRWFFMOD.EXE",
            pvd_volume=b"SLPS_01924",
        ),
        map_script_sha="790006603397ca0e963fcab5bbae4caca6573707c9389aef883b7bbc3fcc7534",
        map_meta_sha="35108aea52ca9ae99c2370d015049d341ebd58cd51b4329d6feca28071b01296",
        features=True,
    ),
    "f": dict(
        name="f",
        addr=None,  # filled from the address manifest below
        exe_sha="8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d",
        exe_name="SLPS_017.27",
        archive_sha="300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb",
        archive_paired=True,
        tick_tail_word2=0xAC2001EC,
        sites=dict(
            play=0x80054B2C, all_key_off=0x80054AFC,
            pause=0x80054CC0, resume=0x80054CA8,
            # Context-matched against the Final sites (see header).
            volume=[0x80054184, 0x800545C0, 0x80054AF4, 0x80054BD0,
                    0x80054DC8],
            stop=[0x80054190, 0x800545CC, 0x80054DD4],
            close=[0x8005419C, 0x800545D8, 0x80054DE0],
            flush=0x800FA9BC, tick_tail=0x800FABB0,
            movie=0x800F6110, directory=0x800564F8,
            save_slot=0x8012802C, sync_read=0x80057D04,
            cd_step_cap_compare=0x800587D4, cd_step_cap_load=0x800587DC,
            cd_driver=0x80059818,
            fade_out=0x80054E90, fade_in=0x80054FA0,
            fade_in_resume=0x80054F70,
            ss_ps_words=[0x8001F088, 0x8001F08C, 0x8001F090],
            mono_setter=0x801016E8,
            sound_select=0x800B7390, options=0x800B6424,
            input=0x8005380C,
            skip_player_slot=0x80127FF4, skip_player_native=0x80069BC4,
            skip_enemy_slot=0x80127FCC, skip_enemy_native=0x80068EA4,
            skip_condition_slot=0x8012C228,
            skip_condition_native=0x800C1354,
            skip_calculation_slot=0x8012BE1C,
            skip_calculation_native=0x800940D8,
            skip_commit_slot=0x8012BE20, skip_commit_native=0x800957A8,
            portrait_request=0x80073150,
            portrait_finish_slot=0x80127FFC,
            portrait_finish_native=0x8006A090,
            prologue=0x800F0054, prologue_native=0x800F0BD0,
            cmd13_slot=0x801271E8, cmd14_slot=0x801271EC,
            ff_vm_step=0x80067894, ff_task_update=0x8005B1B4,
        ),
        media=dict(
            raw_sha="4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25",
            total_sectors=228064, cut=214264, null_da=214564,
            cnf_from=b"SLPS_017.27", boot_name=b"SRWFMOD.EXE",
            pvd_volume=b"SLPS_01727",
        ),
        # Battle-skip display assets: F MAP_EFF.BIN from the
        # original disc and the 782-byte cache metadata captured
        # from the old F build's map state (SHA pinned in
        # tools/build_f_skip_input_probe.py).
        map_script_sha="7d3d06526bb6d72e379249f1818ff722dfb03f245b6888eb6cfd32d7a1355a80",
        map_meta_sha="97cf3ed6c712958f6ec3ed1126f54d04b218e93f7cbd5b5baa8b285b8893ab7b",
        features=True,
    ),
}
TARGETS["f"]["addr"] = _f_addr()


def _fastmem_hooks(t):
    """F-only fastmem: patch F's BIOS memcpy/memset veneers.

    The veneers at 0x8010ec1c (memcpy, BIOS A0/42) and
    0x8010ec2c (memset, BIOS A0/43) open with
    addiu $t2,$zero,160 / jr $t2 / addiu $t1,$zero,service.
    The old F build (tools/build_f_skip_input_probe.py) replaced
    the first word with a jump to its word-based implementation
    and zeroed the delay slot; the third word (service number)
    stays but is unreachable.  Same patch here, targeting
    driver/route_a/route_a_fastmem.c.  Final has no fastmem:
    the experiment is F-only by the user's instruction.
    """
    if t["name"] != "f":
        return []
    return [
        (0x8010EC1C, 0x240A00A0, "ra_fastmem_memcpy", "jump"),
        (0x8010EC20, 0x01400008, None, "zero"),
        (0x8010EC2C, 0x240A00A0, "ra_fastmem_memset", "jump"),
        (0x8010EC30, 0x01400008, None, "zero"),
    ]


def hooks_for(target_name, with_features=None, with_fastmem=False):
    t = TARGETS[target_name]
    if with_features is None:
        with_features = t["features"]
    hooks = _core_hooks(t)
    if with_features:
        hooks += _feature_hooks(t)
    if with_fastmem:
        hooks += _fastmem_hooks(t)
    return hooks


def address_defines(target_name):
    """RA_ADDR_* lines for the generated route_a_config.h."""
    lines = [f"/* Target: {target_name} (tools/route_a_targets.py). */"]
    for key, value in TARGETS[target_name]["addr"].items():
        lines.append(f"#define RA_ADDR_{key.upper()} 0x{value:08x}")
    return lines
