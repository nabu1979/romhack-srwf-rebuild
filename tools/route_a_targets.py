#!/usr/bin/env python3
"""Route A target definitions: F Final (default) and F (main game).

Single source for the resident/boot/media builders.  Final values are
the ones the TRIAL69 build used.  F values come from
manifests/route-a-f-addresses-20261220.json (static identification,
2026-12-20) plus the Volume/Stop/Close call sites, which were
identified by normalized instruction-context matching against the
Final sites (unique 40/40 or 36+/40 matches; see
docs/ROUTE_A_F_PORT.md).  Every hook carries a pinned preimage word;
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
    native_flush=0x80102AEC,
    native_cd_queue=0x8005A828,
    native_cd_slot_done=0x8005C520,
    native_enqueue=0x80056B0C,
    native_cd_cmd=0x8010872C,
    native_cmd13=0x80058254,
    native_cmd14=0x80058388,
    native_vm_step=0x8006AD74,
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
        # pad_held/pad_edge are base+4/base+2, as in Final.
        pad_base=c["pad_held"] - 4,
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
        native_flush=c["native_flush"],
        native_cd_queue=c["cd_queue_api"],
        native_cd_slot_done=c["cd_poll"],
        native_enqueue=c["manager_enqueue"],
        # CD command sender (voice-stop path) not yet identified
        # for F; 0 makes cd_cmd() a no-op.  That path is dormant
        # until the voice/ff hooks are connected (later stage).
        native_cd_cmd=0,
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

    Final only for now: the resident feature code
    (route_a_features.c, voice battle window) still carries Final
    native addresses and Final VM operand values, so connecting
    these on F waits for that port (later stage).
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
        # Battle-skip display assets are not ported yet (F MAP_EFF
        # script SHA differs and the cache metadata is Final's);
        # the resident builder refuses them for F.
        map_script_sha=None,
        map_meta_sha=None,
        features=False,
    ),
}
TARGETS["f"]["addr"] = _f_addr()


def hooks_for(target_name, with_features=None):
    t = TARGETS[target_name]
    if with_features is None:
        with_features = t["features"]
    hooks = _core_hooks(t)
    if with_features:
        if target_name != "final":
            raise ValueError(
                "feature hooks are not ported to F yet "
                "(route_a_features.c still carries Final addresses)")
        hooks += _feature_hooks(t)
    return hooks


def address_defines(target_name):
    """RA_ADDR_* lines for the generated route_a_config.h."""
    lines = [f"/* Target: {target_name} (tools/route_a_targets.py). */"]
    for key, value in TARGETS[target_name]["addr"].items():
        lines.append(f"#define RA_ADDR_{key.upper()} 0x{value:08x}")
    return lines
