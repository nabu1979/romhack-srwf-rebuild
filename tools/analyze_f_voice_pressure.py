#!/usr/bin/env python3
"""Screen converted source gate overlap; this is not an SPU voice trace."""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path


AUTHORITY = "2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def gate_overlap(notes, starts_before_ends):
    """Sweep score ticks, counting each planned native layer as one gate."""
    events = collections.defaultdict(lambda: [0, 0])
    unsupported = 0
    for note in notes:
        tick, duration = note["tick"], note["duration"]
        if type(tick) is not int or type(duration) is not int or tick < 0:
            raise ValueError("invalid planned source interval")
        if duration <= 0:
            unsupported += 1
            continue
        events[tick][0] += 1
        events[tick + duration][1] += 1
    active = peak = over24_points = 0
    first_peak = None
    for tick, (starts, ends) in sorted(events.items()):
        if starts_before_ends:
            active += starts
            if active > peak:
                peak, first_peak = active, tick
            if starts and active > 24:
                over24_points += 1
            active -= ends
        else:
            active -= ends
            if active < 0:
                raise ValueError("unbalanced note intervals")
            active += starts
            if active > peak:
                peak, first_peak = active, tick
            if starts and active > 24:
                over24_points += 1
    if active:
        raise ValueError("unbalanced note intervals")
    return {"peak_planned_gates": peak, "first_peak_tick": first_peak,
            "onset_ticks_over_24": over24_points, "nonpositive_duration_omitted": unsupported}


def main():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    workspace, output = args.workspace.resolve(strict=True), args.out.resolve()
    if output.exists() or not output.is_relative_to(workspace):
        ap.error("output must be a fresh path inside the private workspace")
    base = workspace / "srwf-recovery/private/reconstruction-v5"
    sys.path.insert(0, str(base))
    from prepare_canonical_candidate import verify_candidate
    candidate = base / "canonical-candidate-v3"
    verify_candidate(candidate, AUTHORITY)
    rows = []
    for record in range(65):
        raw = (candidate / "cache" / f"record-{record}" / "shared-plans.json").read_bytes()
        plan = json.loads(raw)
        phases = {}
        for name in ("first", "loop"):
            phase = plan[name]
            if phase is None:
                phases[name] = None
                continue
            notes = phase["notes"]
            phases[name] = {"planned_layer_notes": len(notes), "source_silent_notes": len(phase["silent_notes"]),
                            "ends_before_starts": gate_overlap(notes, False),
                            "starts_before_ends": gate_overlap(notes, True)}
        rows.append({"ss_record": record, "plan_sha256": sha(raw), "phases": phases})
    verify_candidate(candidate, AUTHORITY)
    result = {"status": "SCORE_GATE_PRESSURE_SCREEN_NOT_HARDWARE_VOICE_COUNT",
              "candidate_identity": AUTHORITY, "records": rows,
              "limitations": ["Each cached planned layer is counted from note onset to score duration; this does not model source or SPU allocation, early sample end, release envelopes, or actual audible output.",
                  "Same-tick starts/ends are reported under both possible orderings; neither is established as runtime order.",
                  "First traversal and loop are screened separately; cross-loop tails are not counted.",
                  "Game sound effects and spoken voices are not counted. Source silent-note counts reflect no matching planned region, not proof of an audible missing note.",
                  "Results do not identify the user's reported sound omissions."]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"], len(rows))


if __name__ == "__main__":
    main()
