#!/usr/bin/env python3
"""Rebuild a source-checkpoint seven-record diagnostic, not Preview08's core.

Requires the verified 33/106/family/effect/RR0 source restore, the authenticated
canonical candidate, PS originals and pinned Zig in that restored workspace.
Produces private game-derived components in a new directory under that workspace.
It does not emit a disc or claim runtime or sound acceptance.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


PAIRS = {6: 6, 8: 8, 7: 7, 17: 17, 15: 15, 43: 47, 54: 58}
RECORDS = (6, 7, 8, 15, 17, 47, 58)
EXPECTED = {
    "BGM.BIN": "180b3a6715dd888397b804967b1e0b5423c9249b102eb5745ab07ff117179665",
    "FCORE.BIN": "fe7f117e74490903205d76f507ae48d3eeff20329881e2323ab7336e2717a564",
    "FCORE.bound.BIN": "80fac2044adaecd9c73f5c68be958cf4b805091e0ae0b87eba34e3ad26d6e1fe",
    "SRWFMOD.EXE": "b156b38b9b81e7396ac5207a5667b929eb6f2adbf6bd394b7081cf517357f71e",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("The inherited verification uses assertions; do not use Python -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    out = args.out.resolve()
    if out == workspace or not out.is_relative_to(workspace) or out.exists():
        parser.error("--out must be a fresh directory inside the restored workspace")

    family = workspace / "srwf-recovery/private/family-pack-work"
    source_hashes = {
        "build_family_pack.py": "4de1b59f7d236e6ddeac538fae2d45063390c1012cc156c50d3a7405801063ac",
        "prepare_media.py": "d36e4cfebf34224c0d789aaf48ae466217aa7e953425549292d361fd079d94e5",
    }
    for name, expected in source_hashes.items():
        if digest(family / name) != expected:
            raise ValueError(f"restored source identity mismatch: {name}")
    sys.path.insert(0, str(family))
    import build_family_pack as builder

    builder.RECORDS = RECORDS
    sys.argv = [str(family / "build_family_pack.py"), "--out", str(out)]
    builder.main()  # Preserves the candidate, original source and toolchain guards.

    import prepare_media as media

    media.P = out
    media.PAIRS = PAIRS
    media.SCOPE = ("Preview08 archive reconstruction from verified samples and "
                   "routing; separate saved-source diagnostic core")
    media.MAPPING = {
        "scope": media.SCOPE,
        "entries": [{"ps_archive_entry": k, "ss_record": v}
                    for k, v in PAIRS.items()],
    }
    _, _, _, preparation = media.preparation()
    actual = {name: digest(out / name) for name in EXPECTED}
    if actual != EXPECTED:
        raise ValueError(f"component identity mismatch: {actual}")
    report = {
        "status": "PREPARED_COMPONENTS_NOT_BOOTED",
        "records": list(RECORDS),
        "archive_mapping": PAIRS,
        "component_sha256": actual,
        "builder_source_sha256": source_hashes,
        "native_scalar_patches": preparation["native_scalar_patches"],
        "archive_matches_preview08": True,
        "preview08_core_match": False,
        "limits": [
            "No disc emitted or gameplay/audio acceptance claimed.",
            "Uses the older family generic driver; not the missing Preview08 source.",
            "The inherited build report contains five-family historical wording; "
            "this report gives the actual seven-record scope.",
        ],
    }
    (out / "reconstruction-seven-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
