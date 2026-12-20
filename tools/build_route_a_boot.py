#!/usr/bin/env python3
"""Build Route A boot files (FCORE.BIN + wrapper EXE).

Reuses the authenticated loader_index contract with
archive_policy='preserved-native' (native BGM archive and index
untouched; loader failure falls back to the original EXE).
Target is F Final by default; --target f builds for the F main
game.  Hook addresses/preimages live in tools/route_a_targets.py
(F addresses from manifests/route-a-f-addresses-20261220.json);
every preimage is verified against the pinned EXE before
patching.  Both targets connect the core audio set plus
battle skip / portrait / prologue / voice / ff hooks; F adds
the sound-test 57-item table patches (56 hooks + SetMem).
"""
import argparse, hashlib, inspect, json, struct, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import route_a_targets


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", choices=("final", "f"),
                   default="final")
    for k in ("workspace", "exe", "resident", "out"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--fastmem", action="store_true",
                   help="F only: patch the BIOS memcpy/memset "
                        "veneers to the resident fastmem routines")
    a = p.parse_args()
    if a.out.exists() or "private" not in a.out.parts:
        raise ValueError("fresh private output")
    if a.fastmem and a.target != "f":
        raise ValueError("fastmem is F-only")
    target = route_a_targets.TARGETS[a.target]
    hooks = route_a_targets.hooks_for(a.target,
                                      with_fastmem=a.fastmem)
    exe = a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest() != target["exe_sha"]:
        raise ValueError("executable identity")

    def word(addr):
        return struct.unpack_from("<I", exe, addr - 0x80010000 + 0x800)[0]

    for addr, pre, _sym, _kind in hooks:
        if word(addr) != pre:
            raise ValueError(f"hook preimage {addr:#x}")
    lp = a.workspace / "srwf-recovery/private/native-entry-reconstruction/loader"
    sys.path.insert(0, str(lp))
    import loader_index as loader
    if hashlib.sha256(Path(loader.__file__).read_bytes()).hexdigest() != \
            "0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f":
        raise ValueError("loader source")
    # The loader contract's original form is F (entry 0x800530e4,
    # size 0x135800, SetMem patch 0x800671b0, at most 40 patches
    # including the automatic SetMem patch).  Final adapts four
    # scalars; F needs only the patch-count cap raised (56 hooks
    # + SetMem = 57; the old F build raised it to 58 the same
    # way, and the wrapper body check below bounds the result).
    if a.target == "final":
        loader.ORIGINAL_SHA = target["exe_sha"]
        loader.TARGET_NAME = target["exe_name"] + ";1"
        s = inspect.getsource(loader._scalar_contract)
        for before, after in [("0x800530e4", "0x80055998"),
                              ("0x135800", "0x137800"),
                              ("0x800671b0", "0x80069bd8"),
                              ("1<=len(out)<=40", "1<=len(out)<=55")]:
            if s.count(before) != 1:
                raise ValueError("loader adaptation")
            s = s.replace(before, after)
        exec(compile(s, "<Final scalar contract>", "exec"),
             loader.__dict__)
    elif len(hooks) + 1 > 40:
        s = inspect.getsource(loader._scalar_contract)
        if s.count("1<=len(out)<=40") != 1:
            raise ValueError("loader adaptation")
        s = s.replace("1<=len(out)<=40", "1<=len(out)<=64")
        exec(compile(s, "<F scalar contract>", "exec"),
             loader.__dict__)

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
    for addr, pre, sym, kind in hooks:
        if kind == "zero":
            replacement = 0
        elif kind == "word":
            replacement = sym
        elif kind in ("hi", "lo"):
            # lui/addiu immediate from symbol+addend, keeping
            # the preimage opcode/register (sound-test table).
            name, addend = sym
            target = symbols.get(name)
            if target is None:
                raise ValueError("hook target " + str(sym))
            dest = target + addend
            imm = ((dest + 0x8000) >> 16) & 0xFFFF \
                if kind == "hi" else dest & 0xFFFF
            replacement = (pre & 0xFFFF0000) | imm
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
        target=a.target, fastmem=a.fastmem,
        contract=c, wrapper_code_data_bytes=g["code_data_bytes"],
        wrapper_sha256=hashlib.sha256(g["exe"]).hexdigest(),
        core_sha256=hashlib.sha256(core).hexdigest(),
        core_bytes=len(core), symbols=symbols,
        hooks=[dict(address=hex(a_), symbol=s_, kind=k_)
               for a_, _p, s_, k_ in hooks],
        archive_policy="preserved-native",
        resident_report=report), indent=2) + "\n")
    print("core", len(core), hashlib.sha256(core).hexdigest(),
          "wrapper", g["code_data_bytes"])


if __name__ == "__main__":
    main()
