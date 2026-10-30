"""Exact frozen RR0 diagnostic loader fault matrix, no media writes.

Executes the unchanged saved MIPS-I loader runner with the prepared authentic
fixture and its actual index-source offset. BIOS I/O, CRC calls, and resident
init are explicit stubs: this is not boot, audio, DMA, or emulator acceptance.
Only this authored script and its hash/count-only JSON report are written.
"""
from pathlib import Path
import hashlib
import inspect
import json
import sys

P = Path(__file__).resolve().parent
D = P.parent
N = P.parents[3] / "native-entry-reconstruction"
sys.path.insert(0, str(N / "loader"))
import test_loader as t

FROZEN_SHA = "d95582aac360f8b537f6f4ec6bbfcd7a1e18ff4c1f31a3e65248521748820c74"
FROZEN_BYTES = 229376
sha = lambda b: hashlib.sha256(b).hexdigest()
FAULTS = (
    "none", "missing_aux", "first_short", "short_aux", "corrupt_aux",
    "second_corrupt", "last_corrupt", "short_body", "bad_header",
    "corrupt_body", "two_mib", "copy_corruption", "last_preimage",
    "bad_index_before", "init_failure", "init_index_corrupt",
    "init_scalar_corrupt", "init_source_corrupt",
)


def main():
    prepared = json.loads((P / "preparation.json").read_text())
    build = json.loads((D / "build-compact9-final/build.json").read_text())
    template = (D / "build-compact9-final/FCORE.BIN").read_bytes()
    aux = (P / "FCORE.bound.BIN").read_bytes()
    wrapper = (P / "SRWFMOD.EXE").read_bytes()
    target = t.TARGET.read_bytes()
    c = prepared["contract"]
    assert len(template) == len(aux) == FROZEN_BYTES
    assert sha(template) == build["resident_sha256"] == FROZEN_SHA
    assert sha(target) == c["target_sha256"] == t.l.ORIGINAL_SHA
    assert sha(aux) == c["aux_sha256"] == prepared["resident_bound_sha256"]
    assert sha(wrapper) == prepared["wrapper_sha256"]
    assert c["archive_policy"] == "repacked-stop"
    assert len(c["patches"]) == 34
    assert len({row[0] for row in c["patches"]}) == 34
    assert c["index_block"]["size"] == 640
    index_offset = c["index_block"]["source"] - c["aux_base"]
    assert template[index_offset:index_offset + 640] == bytes(640)
    assert aux[:index_offset] == template[:index_offset]
    assert aux[index_offset + 640:] == template[index_offset + 640:]
    assert sha(aux[index_offset:index_offset + 640]) == c["index_block"]["after_sha256"]
    assert c["init_entry"] == build["symbols"]["srwf_psf_init"]
    assert (0x800671B0, 0x24040002, 0x24040008) in map(tuple, c["patches"])
    g = t.l.generate(c)
    assert g["exe"] == wrapper

    def exact_fixture(size, block=True):
        assert size == len(aux) and block
        return target, aux, c, g

    t.fixture = exact_fixture
    saved_run = inspect.getsource(t.run)
    old = "aux[4096:4736]"
    replacement = "aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]"
    assert saved_run.count(old) == 1
    adapted_run = saved_run.replace(old, replacement)
    exec(compile(adapted_run, "<exact-frozen-rr0-loader-run>", "exec"), t.__dict__)
    rows = []
    for fault in FAULTS:
        rows.append(t.run(len(aux), fault))
        print(f"PASS {fault}", flush=True)
    rows.append(t.run(len(aux), irq_initial=0))
    print("PASS none initial_irq=0", flush=True)
    assert len(rows) == 19
    for row in rows:
        assert row["copy_accelerated_chunks"] == row["load_hazards"] == 0
        assert row["hook_stores"] == (34 if row["fault"] == "none" else 0)
        assert row["index_stores"] == (160 if row["fault"] == "none" else 0)
    result = dict(
        status="PASS_EXACT_RR0_DIAGNOSTIC_LOADER_INSTRUCTION_MODEL",
        candidate_identity=build["candidate_identity"],
        resident_template_sha256=sha(template),
        resident_bound_sha256=sha(aux),
        resident_bytes=len(aux),
        wrapper_sha256=sha(wrapper),
        wrapper_bytes=len(wrapper),
        original_target_sha256=sha(target),
        preparation_sha256=sha((P / "preparation.json").read_bytes()),
        base_test_source_sha256=sha((N / "loader/test_loader.py").read_bytes()),
        loader_source_sha256=sha((N / "loader/loader_index.py").read_bytes()),
        test_source_sha256=sha(Path(__file__).read_bytes()),
        saved_runner_sha256=sha(saved_run.encode()),
        adapted_runner_sha256=sha(adapted_run.encode()),
        scalar_publication_count=34,
        index_publication_words=160,
        cases=rows,
        scope=[
            "Exact prepared wrapper, frozen resident with only authenticated index binding, and original target fixture.",
            "All loader copy-loop instructions execute without acceleration; 34 scalar and160 index-word publication observed.",
            "BIOS I/O, CRC calls and native init are explicit stubs; no game, emulator, audio, DMA or WCET acceptance.",
            "Saved runner changed only by fixture substitution and authentic index-source offset; original/aux/media files read only.",
        ],
    )
    (P / "loader-tests.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"], flush=True)


if __name__ == "__main__":
    main()
