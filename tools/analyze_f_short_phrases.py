#!/usr/bin/env python3
"""Research shorter source-note matches; never changes or approves a song map."""
import argparse
import copy
import hashlib
import importlib.util
import json
import random
from pathlib import Path


SOURCE_SHA = "35159920f3015f3cec5cd095288e8e00d7d9575fe3b95497160985a29b6ef4f0"
REPORT_SHA = "0ea4bbb571e022157ca67a741dfb422e32071890913111958b00a6162717d399"
CONTROLS = {6: 6, 7: 7, 8: 8, 15: 15, 17: 17, 43: 47, 54: 58}
UNRESOLVED = {"limited_or_conflicting_long_phrase", "no_distinctive_long_phrase",
              "identical_payload_registration_tie"}
SHUFFLE_CASES = (19, 23, 26, 29, 32)
SHUFFLE_TRIALS = 20


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--phrase-report", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    root = args.workspace.resolve(strict=True)
    output = args.out.resolve()
    if output.exists() or not output.is_relative_to(root):
        ap.error("output must be a fresh path inside the private workspace")
    src = root / "srwf-recovery/private/mapping-phrase-evidence/phrase_evidence.py"
    if sha(src.read_bytes()) != SOURCE_SHA or sha(args.phrase_report.read_bytes()) != REPORT_SHA:
        raise ValueError("source or long-phrase report identity mismatch")
    spec = importlib.util.spec_from_file_location("f_phrase_source", src)
    phrase = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(phrase)
    ps, ss, provenance = phrase.load_catalogs(phrase.INVENTORY / "inputs/ps-f/files/BGM.BIN",
                                               phrase.HERE.parent / "ss-recovered/inputs/ss-f/files/BGM.BIN")
    report = json.loads(args.phrase_report.read_text())
    baseline = {r["ps_index"]: r for r in report["analyses"]["strict_semitone"]["ps_rows"]}
    unresolved = sorted(i for i, row in baseline.items() if row["label"] in UNRESOLVED)
    selected = {i: ps[i] for i in sorted(set(unresolved) | set(CONTROLS))}
    negative = copy.deepcopy(selected)
    for record in negative.values():
        for notes in record["channels"].values():
            reverse_keys = [note["key"] for note in reversed(notes)]
            for note, key in zip(notes, reverse_keys):
                note["key"] = key
    phrase.SEED_NOTES = 8
    phrase.MIN_PITCH_CLASSES = 4

    def scan(catalog, with_witnesses=False):
        matches = phrase.find_matches(catalog, ss)
        by_ps = {i: [] for i in catalog}
        for (pi, si), runs in sorted(matches.items()):
            if len(runs) > 750:
                # Never silently turn a bounded search into a negative result.
                by_ps[pi].append({"ss_index": si, "status": "TOO_MANY_RAW_MATCHES"})
                continue
            coherent = phrase.coherent_matches(runs, ss[si])
            pc = phrase.coverage(catalog[pi], coherent, "ps")
            sc = phrase.coverage(ss[si], coherent, "ss")
            row = {"ss_index": si, "coherent_notes": sum(m["length"] for m in coherent),
                              "longest_run": max((m["length"] for m in coherent), default=0),
                              "runs": len(coherent), "ps_time_fraction": pc["time_union_fraction"],
                              "ps_note_fraction": pc["all_note_fraction"],
                              "ps_channels": len(pc["channel_coverage"]),
                              "ss_time_fraction": sc["time_union_fraction"],
                              "ss_payload_sha256": ss[si]["payload_sha256"]}
            if with_witnesses:
                row["witnesses"] = []
                for m in coherent:
                    left = catalog[pi]["channels"][m["ps_channel"]][m["ps_start"]:m["ps_start"] + m["length"]]
                    right = ss[si]["channels"][m["ss_channel"]][m["ss_start"]:m["ss_start"] + m["length"]]
                    if (len(left) != m["length"] or len(right) != m["length"]
                            or {a["key"] - b["key"] for a, b in zip(left, right)} != {m["transposition"]}
                            or phrase.fit_rhythm(left, right, catalog[pi]["ppqn"], ss[si]["ppqn"]) is None):
                        raise ValueError("source witness re-audit failed")
                    row["witnesses"].append({"notes": m["length"],
                        "ps": phrase.source_locator(catalog[pi], m["ps_channel"], m["ps_start"], m["length"]),
                        "ss": phrase.source_locator(ss[si], m["ss_channel"], m["ss_start"], m["length"])})
            by_ps[pi].append(row)
        return {str(pi): sorted(rows, key=lambda r: (-r.get("coherent_notes", -1), r["ss_index"]))
                for pi, rows in by_ps.items()}

    real = scan(selected, with_witnesses=True)
    print("real scan complete", flush=True)
    reverse = scan(negative)
    print("negative scan complete", flush=True)
    shuffled = {str(i): [] for i in SHUFFLE_CASES}
    for trial in range(SHUFFLE_TRIALS):
        sample = copy.deepcopy({i: selected[i] for i in SHUFFLE_CASES})
        for i, record in sample.items():
            for channel, notes in record["channels"].items():
                keys = [n["key"] for n in notes]
                random.Random(f"f-short-research-v1:{trial}:{i}:{channel}").shuffle(keys)
                for note, key in zip(notes, keys):
                    note["key"] = key
        rows = scan(sample)
        for i in SHUFFLE_CASES:
            values = rows[str(i)]
            if any(v.get("status") == "TOO_MANY_RAW_MATCHES" for v in values):
                raise ValueError("incomplete shuffled control scan")
            shuffled[str(i)].append(max((v["coherent_notes"] for v in values), default=0))
    print("20 shuffle controls complete", flush=True)
    for pi, si in CONTROLS.items():
        if not any(r["ss_index"] == si and r.get("longest_run", 0) >= 12 for r in real[str(pi)]):
            raise ValueError(f"positive control missing: {pi} -> {si}")
    payload = {"status": "SHORT_PHRASE_RESEARCH_NOT_A_MAPPING", "method": {
        "seed_notes": 8, "minimum_pitch_classes": 4,
        "other_matching_rules": "saved strict-semitone affine-rhythm method",
        "negative_control": "reverse pitch order independently within each PS channel, retaining onset times",
        "negative_limits": "Reversal can retain palindromes. Pitch shuffles preserve per-channel key distributions and onsets but are not a realistic music null model. Cases were selected after examining the 8-note results; neither control provides a calibrated probability.",
        "output": "all competing SS results; excessive raw matches are explicitly marked",
        "mapping_adopted": False},
        "provenance": provenance, "prior_report_sha256": REPORT_SHA,
        "positive_controls": CONTROLS, "unresolved_ps_indices": unresolved,
        "actual": real, "reverse_pitch_control": reverse,
        "shuffle_control": {"trials": SHUFFLE_TRIALS, "cases": list(SHUFFLE_CASES),
                            "seed": "f-short-research-v1:<trial>:<ps>:<channel>",
                            "maximum_coherent_notes_across_all_ss": shuffled}}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n")
    print("wrote", output, flush=True)


if __name__ == "__main__":
    main()
