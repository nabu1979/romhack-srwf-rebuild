#!/usr/bin/env python3
"""Exercise the linked private SoundSelect label hook on a synthetic MIPS model."""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--build", type=Path, required=True)
    args = ap.parse_args()
    workspace, build = args.workspace.resolve(strict=True), args.build.resolve(strict=True)
    if not build.is_relative_to(workspace):
        ap.error("private build must be inside the restored workspace")
    source = workspace / "srwf-code-recovery/tools/test_psf_resident_loader.py"
    if sha(source.read_bytes()) != "83db0efe8994ae3415beb6c321ea962f3931f2201a24e6495394d7c24a8a5208":
        raise ValueError("MIPS model source identity mismatch")
    sys.path.insert(0, str(source.parent))
    from test_psf_resident_loader import Machine, words

    report = json.loads((build / "reconstruction-seven-report.json").read_text())
    meta = json.loads((build / "build.json").read_text())
    core = (build / "FCORE.BIN").read_bytes()
    if not report.get("soundselect_extension") or sha(core) != report["core_sha256"] or sha(core) != meta["resident_sha256"]:
        raise ValueError("not the recorded SoundSelect resident")
    start, end = meta["code_ranges"][0]
    code = words(core[start - 0x80200000:end - 0x80200000], start)
    hook = meta["symbols"]["srwf_soundselect_label"]
    expected = [b"033\xff", b"044\xff", b"055\xff", b"056\xff", b"057\xff", b"067\xff", b"068\xff"]
    results = []
    for label in (0, 1, 239, *range(240, 247), 247, 255, 256, 0xffffffff):
        initial = [(0x10000 + i * 73) & 0xffffffff for i in range(32)]
        initial[0], initial[4], initial[5] = 0, 0x80020000, label
        initial[29], initial[31] = 0x801f0000, 0x80002000
        machine = Machine(code, hook, initial)
        for offset in range(0, 256, 4):
            machine.put(0x801eff00 + offset, 0, 4)
        calls = 0
        for steps in range(200):
            if machine.pc == initial[31]:
                break
            if machine.pc == 0x8006805c:
                assert machine.r[4] == initial[4] and machine.r[5] == label
                calls += 1
                machine.r[2] = 0x80123450  # Synthetic original-label return.
                machine.pc, machine.next_pc = machine.r[31], machine.r[31] + 4
            else:
                machine.step()
        else:
            raise AssertionError("hook failed to return")
        assert all(machine.r[i] == initial[i] for i in (*range(16, 24), 28, 29, 30, 31))
        assert not machine.load_hazards
        if 240 <= label < 247:
            offset = machine.r[2] - 0x80200000
            assert calls == 0 and 0 <= offset <= len(core) - 4
            assert core[offset:offset + 4] == expected[label - 240]
        else:
            assert calls == 1 and machine.r[2] == 0x80123450
        results.append({"label": label, "steps": steps, "original_label_calls": calls})
    out = build / "soundselect-hook-model-report.json"
    if out.exists():
        raise ValueError("refusing to overwrite previous test result")
    result = {"status": "PASS_LINKED_SOUNDSELECT_LABEL_SYNTHETIC_MIPS", "core_sha256": sha(core),
              "cases": results, "limits": ["Original label routine is stubbed.",
                                               "Not a GUI, route, timing or audio test."]}
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"], len(results))


if __name__ == "__main__":
    main()
