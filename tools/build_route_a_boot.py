#!/usr/bin/env python3
"""Build Route A PoC-A boot files (FCORE.BIN + SRWFMOD.EXE wrapper).

Reuses the authenticated loader_index contract exactly like
build_final_boot_probe.py, with archive_policy='preserved-native'
(native F_BGM.BIN and index untouched; loader failure falls back to
the original EXE).  Hook set is the Route A subset of the 35 audio
hooks plus Flush/tick-tail/blocking-IO points; every preimage is
verified against the pinned Final EXE before patching.
"""
import argparse, hashlib, inspect, json, struct, subprocess, sys
from pathlib import Path

# address, preimage, symbol, kind.  Preimages from
# manifests/final-audio-hooks-20261103.json and the blocking-IO plan
# in tools/plan_final_audio_hooks.py, re-verified against the EXE.
HOOKS = [
    (0x800573e0, 0x0c03fb33, "ra_play", "call"),
    (0x800573b0, 0x0c0403fb, "ra_all_key_off", "call"),
    (0x80057574, 0x0c03fb1e, "ra_pause", "call"),
    (0x8005755c, 0x0c03fba2, "ra_resume", "call"),
    (0x80056a38, 0x0c04030b, "ra_volume", "call"),
    (0x80056e74, 0x0c04030b, "ra_volume", "call"),
    (0x800573a8, 0x0c04030b, "ra_volume", "call"),
    (0x80057484, 0x0c04030b, "ra_volume", "call"),
    (0x80057698, 0x0c04030b, "ra_volume", "call"),
    (0x80056a44, 0x0c0401af, "ra_stop", "call"),
    (0x80056e80, 0x0c0401af, "ra_stop", "call"),
    (0x800576a4, 0x0c0401af, "ra_stop", "call"),
    (0x80056a50, 0x0c03f036, "ra_close", "call"),
    (0x80056e8c, 0x0c03f036, "ra_close", "call"),
    (0x800576b0, 0x0c03f036, "ra_close", "call"),
    (0x800ff7e0, 0x0c040abb, "ra_flush_wrapper", "call"),
    (0x800ff9d4, 0x3c018015, "ra_tick_tail", "jump"),
    (0x800ff9d8, 0xac203b84, None, "zero"),
    (0x800faf34, 0x0c01a379, "ra_movie_play", "call"),
    (0x80058dc8, 0x27bdffc0, "ra_directory_silent", "jump"),
    (0x80058dcc, 0x00803021, None, "zero"),
    (0x8012a484, 0x8006d460, "ra_save_silent", "pointer"),
    # PoC-B: synchronous CD read entry (addiu $sp,$sp,-0x28);
    # veneer waits for a resident chunk, replays it, jumps back.
    (0x8005a6ac, 0x27bdffd8, "ra_sync_read", "jump"),
    # PoC-B TRIAL04: native CD data-read step cap.  The queue
    # driver's data path (state 0x87, 0x8005b0e0) reads at most
    # 0x1400 bytes per driver step, and each step re-opens the
    # file through the BIOS helper (open/seek/read/close), so
    # the effective loader rate was ~5120 bytes per step period
    # -- about the 50,400 byte/s playback consumption, which
    # made head arrival take ~10s and starved the first loop.
    # Raise the cap to 0x4000 (one slot pair) at both the
    # compare and the load; the step size stays bounded by the
    # request's remaining bytes, so native loads only complete
    # in fewer, longer steps.  Immediate must stay <= 0x7fff:
    # sltiu sign-extends it.
    (0x8005b1a4, 0x2c621400, 0x2c624000, "word"),
    (0x8005b1ac, 0x24101400, 0x24104000, "word"),
    # TRIAL09: main-context loader drive at the CD driver entry
    # (addiu $sp,$sp,-0x78); veneer replays it, continues at
    # 0x8005c204.  Only new hook over the TRIAL05 base.
    (0x8005c200, 0x27bdff88, "ra_cd_driver", "jump"),
    # Fade linkage: manager crescendo (cmd5 fade-out) and
    # decrescendo (cmd6 fade-in) call sites, plus the fade-in
    # handler's resume site (unhooked in TRIAL05/09/13, so a
    # fade-in resume never reached the stream).  Without these
    # the stream ignores the fade: full volume through cmd5,
    # cut by the stop hook, and the sound-test stop button
    # (fade-out only) never silences it.
    (0x80057760, 0x0c03f0e4, "ra_fade_out", "call"),
    (0x80057870, 0x0c03f073, "ra_fade_in", "call"),
    (0x80057840, 0x0c03fba2, "ra_resume", "call"),
    # Options "sound" SS/PS switch (docs section 32): the value
    # strings are text resource sub23 at 0x8001f176, two 4-byte
    # entries indexed by config bit4 (0=mono, 1=stereo).  The
    # entries are unaligned, so three aligned word patches cover
    # them while preserving the neighbouring bytes (23 ff / ff ee):
    # index0 "SS\0\0" (28 28 00 00, bit4=0), index1 "PS\0\0"
    # (25 28 00 00, bit4=1, the boot default).  Glyph codes are
    # ASCII-0x2b (S=0x28, space=0x00 verified, P=0x25).
    (0x8001f174, 0xbdd1ff23, 0x2828ff23, "word"),
    (0x8001f178, 0xb5a8dad8, 0x28250000, "word"),
    (0x8001f17c, 0xeeff99db, 0xeeff0000, "word"),
    # Stereo fixed: the mono setter at 0x8010650c is
    # addiu $v0,$zero,1; lui $at,0x8015; jr $ra;
    # sb $v0,0x190c($at) (driver mono flag 0x8015190c).  Writing
    # 0 instead makes every cmd12 path leave the driver in
    # stereo, so selecting SS (bit4=0, formerly mono) does not
    # mono-ize native playback.  Same change as the strings.
    (0x8010650c, 0x24020001, 0x24020000, "word"),
    # Sound-select SELECT toggle: generation-entry jump hooks
    # (addiu $sp,$sp,-32 at the sound select 0x800ba704,
    # addiu $sp,$sp,-72 at the options 0x800b970c); veneers
    # record the screen, replay the addiu, continue at +4.
    (0x800ba704, 0x27bdffe0, "ra_sound_select_enter", "jump"),
    (0x800b970c, 0x27bdffb8, "ra_options_enter", "jump"),
    # Pad input update wrapper (addiu $sp,$sp,-24 at
    # 0x800560c0) for the SELECT-toggle re-entry injection.
    (0x800560c0, 0x27bdffe8, "ra_input_update", "jump"),
    # Original-project features (section 42): battle skip VM
    # handler pointer slots, portrait reuse guard, R1 prologue
    # fast-forward.  Preimages from plan_final_audio_hooks.py
    # (--battle-skip/--portrait/--prologue), re-verified here.
    (0x8012a44c, 0x8006c68c, "ra_skip_player", "pointer"),
    (0x8012a424, 0x8006b96c, "ra_skip_enemy", "pointer"),
    (0x8012e6f4, 0x800c4b30, "ra_skip_condition", "pointer"),
    (0x8012e2cc, 0x800972ac, "ra_skip_calculation", "pointer"),
    (0x8012e2d0, 0x8009897c, "ra_skip_commit", "pointer"),
    (0x800760fc, 0x27bdffc8, "ra_portrait_request", "jump"),
    (0x80076100, 0xafb00018, None, "zero"),
    (0x8012a454, 0x8006cb58, "ra_portrait_finish", "pointer"),
    (0x800f4a64, 0x0c03d5d5, "ra_prologue_update", "call"),
    # Voice diagnostics (section 43): sound manager command
    # table 0x801295b8 stride 4; cmd13 voice play handler
    # 0x80058254 at +52, cmd14 voice stop handler 0x80058388
    # at +56.  Observation-only wrappers record and call through.
    (0x801295ec, 0x80058254, "ra_voice_cmd13", "pointer"),
    (0x801295f0, 0x80058388, "ra_voice_cmd14", "pointer"),
    # Circle fast-forward (section 45): the native VM step
    # call site in the frame update; veneer runs the native
    # step plus extra steps while Circle is held in battle.
    (0x8006a2bc, 0x0c01ab5d, "ra_ff_vm_step", "call"),
    # Task-pool logic update call site inside the per-frame
    # task function (section 46): veneer repeats the logic
    # update while Circle is held in battle.
    (0x8005d8c0, 0x0c01770a, "ra_ff_task_update", "call"),
]
EXE_SHA = "94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("workspace", "exe", "resident", "out"):
        p.add_argument("--" + k, type=Path, required=True)
    a = p.parse_args()
    if a.out.exists() or "private" not in a.out.parts:
        raise ValueError("fresh private output")
    exe = a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest() != EXE_SHA:
        raise ValueError("Final executable identity")

    def word(addr):
        return struct.unpack_from("<I", exe, addr - 0x80010000 + 0x800)[0]

    for addr, pre, _sym, _kind in HOOKS:
        if word(addr) != pre:
            raise ValueError(f"hook preimage {addr:#x}")
    lp = a.workspace / "srwf-recovery/private/native-entry-reconstruction/loader"
    sys.path.insert(0, str(lp))
    import loader_index as loader
    if hashlib.sha256(Path(loader.__file__).read_bytes()).hexdigest() != \
            "0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f":
        raise ValueError("loader source")
    loader.ORIGINAL_SHA = EXE_SHA
    loader.TARGET_NAME = "SLPS_019.24;1"
    s = inspect.getsource(loader._scalar_contract)
    for before, after in [("0x800530e4", "0x80055998"),
                          ("0x135800", "0x137800"),
                          ("0x800671b0", "0x80069bd8"),
                          ("1<=len(out)<=40", "1<=len(out)<=55")]:
        if s.count(before) != 1:
            raise ValueError("loader adaptation")
        s = s.replace(before, after)
    exec(compile(s, "<Final scalar contract>", "exec"), loader.__dict__)

    elf = (a.resident / "resident.elf").read_bytes()
    report = json.loads((a.resident / "report.json").read_text())
    if hashlib.sha256(elf).hexdigest() != report["elf_sha256"]:
        raise ValueError("resident identity")
    off = struct.unpack_from("<I", elf, 32)[0]
    ent, n = struct.unpack_from("<HH", elf, 46)
    sections = [struct.unpack_from("<10I", elf, off + i * ent)
                for i in range(n)]
    sections = [x for x in sections if x[2] & 2 and x[5]]
    end = max(x[3] + x[5] for x in sections)
    if not all(0x80200000 <= x[3] < x[3] + x[5] <= 0x80600000
               for x in sections):
        raise ValueError("resident geometry")
    core = bytearray((end - 0x80200000 + 2047) // 2048 * 2048)
    code, zero = [], []
    for x in sections:
        if x[1] == 8:  # SHT_NOBITS = BSS
            zero.append([x[3], x[3] + x[5]])
        else:
            core[x[3] - 0x80200000:x[3] - 0x80200000 + x[5]] = \
                elf[x[4]:x[4] + x[5]]
        if x[2] & 4:
            code.append([x[3], x[3] + x[5]])
    symbols = {}
    for line in subprocess.check_output(
            ["nm", str(a.resident / "resident.elf")], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3:
            symbols[parts[2]] = int(parts[0], 16)
    patches = []
    for addr, pre, sym, kind in HOOKS:
        if kind == "zero":
            replacement = 0
        elif kind == "word":
            replacement = sym
        else:
            target = symbols.get(sym)
            if target is None or not any(lo <= target < hi
                                          for lo, hi in code):
                raise ValueError("hook target " + str(sym))
            replacement = target if kind == "pointer" else \
                (0x0c000000 if kind == "call" else 0x08000000) | \
                ((target >> 2) & 0x3ffffff)
        patches.append([addr, pre, replacement])
    c = loader.make_contract(exe, bytes(core), patches,
                             init_entry=symbols["ra_init"],
                             code_ranges=code, zero_ranges=zero,
                             archive_policy="preserved-native")
    g = loader.generate(c, target_name=loader.TARGET_NAME)
    if g["code_data_bytes"] > 4096:
        raise ValueError("wrapper overflow")
    a.out.mkdir(parents=True)
    (a.out / "FCORE.BIN").write_bytes(core)
    (a.out / "SRWFMOD.EXE").write_bytes(g["exe"])
    (a.out / "build.json").write_text(json.dumps(dict(
        contract=c, wrapper_code_data_bytes=g["code_data_bytes"],
        wrapper_sha256=hashlib.sha256(g["exe"]).hexdigest(),
        core_sha256=hashlib.sha256(core).hexdigest(),
        core_bytes=len(core), symbols=symbols,
        hooks=[dict(address=hex(a_), symbol=s_, kind=k_)
               for a_, _p, s_, k_ in HOOKS],
        archive_policy="preserved-native",
        resident_report=report), indent=2) + "\n")
    print("core", len(core), hashlib.sha256(core).hexdigest(),
          "wrapper", g["code_data_bytes"])


if __name__ == "__main__":
    main()
