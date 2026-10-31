#!/usr/bin/env python3
"""Model the private diagnostic loader; BIOS, CRC and native init are stubs."""
import argparse
import hashlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--media", type=Path, required=True)
    args = parser.parse_args()
    workspace, media = args.workspace.resolve(strict=True), args.media.resolve(strict=True)
    if not media.is_relative_to(workspace):
        parser.error("private media must be inside the restored workspace")
    source = workspace / "srwf-recovery/private/native-entry-reconstruction/loader/test_loader.py"
    if sha(source.read_bytes()) != "a669a90f4769e8a2be2d14ad95ccf69405850318ee65da562d2ae30b66d9fa2e":
        raise ValueError("loader model source identity mismatch")
    sys.path.insert(0, str(source.parent))
    spec = importlib.util.spec_from_file_location("f_loader_model", source)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    contract = json.loads((media / "media-preparation.json").read_text())["contract"]
    aux = (media / "FCORE.bound.BIN").read_bytes()
    target = model.TARGET.read_bytes()
    generated = model.l.generate(contract)
    if sha(target) != model.l.ORIGINAL_SHA or generated["exe"] != (media / "SRWFMOD.EXE").read_bytes():
        raise ValueError("original executable or generated wrapper mismatch")

    def fixture(size, block=True):
        assert size == len(aux) and block
        return target, aux, contract, generated

    model.fixture = fixture
    run_source = inspect.getsource(model.run)
    old = "aux[4096:4736]"
    new = "aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]"
    if run_source.count(old) != 1 or run_source.count("steps<2000000") != 1:
        raise ValueError("unexpected model boundaries")
    run_source = run_source.replace(old, new).replace("steps<2000000", "steps<8000000")
    exec(compile(run_source, "<actual-private-loader>", "exec"), model.__dict__)
    faults = ["none", "missing_aux", "first_short", "short_aux", "corrupt_aux", "second_corrupt",
              "last_corrupt", "short_body", "bad_header", "corrupt_body", "two_mib", "copy_corruption",
              "last_preimage", "bad_index_before", "init_failure", "init_index_corrupt",
              "init_scalar_corrupt", "init_source_corrupt"]
    rows = []
    for fault in faults:
        rows.append(model.run(len(aux), fault))
        print(fault, flush=True)
    rows.append(model.run(len(aux), irq_initial=0))
    report = {"status": "PASS_PRIVATE_LOADER_INSTRUCTION_MODEL_WITH_STUBS", "cases": rows,
              "resident_sha256": sha(aux), "wrapper_sha256": sha(generated["exe"]),
              "instruction_cap": 8000000,
              "limits": ["BIOS I/O, CRC and native init are stubbed.",
                         "No native game, timing or audio acceptance."]}
    destination = media / "f-loader-model-report.json"
    if destination.exists():
        raise ValueError("refusing to overwrite prior model result")
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(report["status"], flush=True)


if __name__ == "__main__":
    main()
