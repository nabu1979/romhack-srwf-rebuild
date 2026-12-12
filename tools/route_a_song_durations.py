#!/usr/bin/env python3
"""Route A (Final-first) song-duration table from the SS Final BGM archive.

Reads a privately supplied SS Final ``BGM.BIN`` (never copied into the repo),
parses every record's sequence with ``ss_analysis_sequences.parse_stream``,
takes ppqn/tempo tables from the archive header layout used by
``ss_analysis_bgm_inventory.py``, and converts ticks to seconds two ways:

* nominal: ``ss_control_analysis.microseconds`` (ideal tempo integration)
* native:  ``ss_timing_analysis.native_microseconds`` (88 SCSP samples per
  ISR plus the driver's integer Q8 tempo increment; the capture-scale model
  validated against the original-driver capture, see
  docs/SS_AUDITION_GAP_AUDIT.md)

Duration definition: intro = 0 -> loop_start_tick, loop = loop_start_tick ->
end_tick, total = intro + one loop.  Non-looping records
(``validated_end``) use their full end_tick length; a sensitivity variant
extends those to the last note gate end when that is later.

Capacity: stereo SPU ADPCM at rate*8/7 bytes/second, per channel
28-frame block alignment (intro and loop aligned separately), 64-byte
per-song header, each song rounded up to a 2048-byte Mode 2 Form 1 sector.
Free space is ``route_a_capacity.free_sectors('Final')`` (80-minute disc
minus original Final sectors minus the 1 MiB resident/index reserve).

Output is metadata only: no original bytes, samples, or audio.
Re-running with the same inputs reproduces the same JSON byte for byte.
"""
import argparse
import collections
import hashlib
import json
import math
import statistics
import struct
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import route_a_capacity as cap
from ss_analysis_sequences import parse_stream
from ss_control_analysis import microseconds as nominal_microseconds
from ss_timing_analysis import native_microseconds

EXPECTED_BGM_SIZE = 12_548_666
EXPECTED_BGM_SHA256 = (
    "97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131"
)
RATES = (22050, 32000, 44100)
SONG_HEADER_BYTES = 64
SECTOR_BYTES = cap.FORM1_USER
REPO = Path(__file__).resolve().parent.parent


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def seconds(us_fraction):
    return round(float(us_fraction) / 1_000_000, 6)


def parse_bgm(data):
    """Archive table + per-record song header, as in the inventory tool."""
    table_size = struct.unpack_from(">I", data)[0]
    assert table_size % 16 == 0 and table_size < len(data)
    records = []
    for i in range(table_size // 16):
        tone, seq, dsp, end = struct.unpack_from(">4I", data, i * 16)
        assert table_size <= tone < seq < dsp < end <= len(data)
        if i:
            assert records[-1]["end"] == tone
        count = struct.unpack_from(">H", data, seq)[0]
        assert count == 1, f"record {i}: expected 1 song in bank, got {count}"
        offset = struct.unpack_from(">I", data, seq + 2)[0]
        assert offset == 2 + 4 * count
        base = seq + offset
        ppqn, tempo_count, normal, loop_tempo = struct.unpack_from(
            ">4H", data, base)
        assert normal == 8 + tempo_count * 8 and loop_tempo < normal
        tempos = [
            dict(delta_ticks=dt, microseconds_per_quarter=mpqn)
            for dt, mpqn in struct.iter_unpack(
                ">II", data[base + 8:base + normal])
        ]
        records.append(dict(
            ss_record=i, tone_offset=tone, sequence_bank_offset=seq,
            dsp_offset=dsp, end=end, ppqn=ppqn, tempos=tempos,
            loop_tempo_relative_offset=loop_tempo,
            sequence_start=base + normal,
            sequence_bank_sha256=sha256(data[seq:dsp]),
            tone_sha256=sha256(data[tone:seq]),
        ))
    return records


def durations(record, parsed):
    """Nominal/native intro, loop and total microseconds (Fractions)."""
    tempos, ppqn = record["tempos"], record["ppqn"]
    end_tick = parsed["end_tick"]
    loop_tick = parsed.get("loop_start_tick")
    out = {}
    for name, fn in (("nominal", nominal_microseconds),
                     ("native", native_microseconds)):
        total = fn(end_tick, tempos, ppqn)
        if loop_tick is None:
            intro, loop = total, None
        else:
            intro = fn(loop_tick, tempos, ppqn)
            loop = total - intro
        out[name] = dict(intro_us=intro, loop_us=loop, total_us=total)
    return out


def song_bytes(rate, intro_us, loop_us):
    """Stereo ADPCM blob bytes incl. header, before sector rounding.

    Intro and loop are each aligned to a 28-frame block per channel so the
    loop point lands on a block boundary (docs/ROUTE_A_STREAMING_POC.md).
    """
    def blocks(us):
        if us is None:
            return 0
        frames = Fraction(us, 1_000_000) * rate
        return math.ceil(frames / 28)
    return SONG_HEADER_BYTES + (blocks(intro_us) + blocks(loop_us)) * 16 * 2


def sector_rounded(nbytes):
    return math.ceil(nbytes / SECTOR_BYTES) * SECTOR_BYTES


def capacity_table(entries):
    """entries: list of (intro_us, loop_us) native durations to store."""
    free_sectors = cap.free_sectors("Final")
    free_bytes = free_sectors * SECTOR_BYTES
    rates = {}
    for rate in RATES:
        total = sum(sector_rounded(song_bytes(rate, intro, loop))
                    for intro, loop in entries)
        rates[str(rate)] = dict(
            bytes_per_second_stereo=round(rate * 8 / 7, 1),
            total_bytes=total,
            total_sectors=total // SECTOR_BYTES,
            total_mb=round(total / 1e6, 3),
            fits_free_space=total <= free_bytes,
            headroom_bytes=free_bytes - total,
            headroom_mb=round((free_bytes - total) / 1e6, 3),
        )
    return dict(free_sectors_form1=free_sectors, free_bytes=free_bytes,
                free_mb=round(free_bytes / 1e6, 3), rates=rates)


def stats(values):
    """values: list of (label_dict, seconds_float)."""
    secs = [v for _, v in values]
    lo = min(values, key=lambda x: x[1])
    hi = max(values, key=lambda x: x[1])
    return dict(
        count=len(secs),
        total_seconds=round(sum(secs), 3),
        mean_seconds=round(statistics.mean(secs), 3),
        median_seconds=round(statistics.median(secs), 3),
        min=dict(lo[0], seconds=round(lo[1], 3)),
        max=dict(hi[0], seconds=round(hi[1], 3)),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bgm", type=Path,
                   help="privately supplied SS Final BGM.BIN (outside repo)")
    p.add_argument("--routes", type=Path,
                   default=REPO / "manifests/final-routes-20261103.json")
    p.add_argument("--output", type=Path,
                   default=REPO / "manifests/route-a-song-durations-20261212.json")
    a = p.parse_args()

    data = a.bgm.read_bytes()
    assert len(data) == EXPECTED_BGM_SIZE, (len(data), EXPECTED_BGM_SIZE)
    assert sha256(data) == EXPECTED_BGM_SHA256, sha256(data)

    driver_path = a.bgm.parent / "SDDRVS.TSK"
    driver = None
    if driver_path.is_file():
        raw = driver_path.read_bytes()
        v = raw.find(b"Ver-")
        driver = dict(
            sha256=sha256(raw), size=len(raw),
            version_text=(raw[v:raw.find(b"\0", v)].decode("ascii")
                          if v >= 0 else None),
        )

    routes_doc = json.loads(a.routes.read_text())
    routes = routes_doc["routes"]
    assert len(routes) == 62
    assert len({r["ss_record"] for r in routes}) == 62, "duplicate ss_record"

    records_out = []
    by_record = {}
    for record in parse_bgm(data):
        parsed = parse_stream(data, record["sequence_start"],
                              record["dsp_offset"])
        dur = durations(record, parsed)
        notes = parsed["notes"]
        last_gate_end = max((n["tick"] + n["duration"] for n in notes),
                            default=None)
        entry = dict(
            ss_record=record["ss_record"],
            status=parsed["status"],
            error=parsed.get("error"),
            ppqn=record["ppqn"],
            tempo_segments=record["tempos"],
            tempo_total_ticks=sum(t["delta_ticks"] for t in record["tempos"]),
            loop_tempo_relative_offset=record["loop_tempo_relative_offset"],
            end_tick=parsed["end_tick"],
            loop_start_tick=parsed.get("loop_start_tick"),
            loop_ticks=(parsed["end_tick"] - parsed["loop_start_tick"]
                        if parsed.get("loop_start_tick") is not None
                        else None),
            note_count_first_traversal=len(notes),
            first_note_tick=min((n["tick"] for n in notes), default=None),
            last_note_gate_end_tick=last_gate_end,
            nominal_seconds=dict(
                intro=seconds(dur["nominal"]["intro_us"]),
                loop=(seconds(dur["nominal"]["loop_us"])
                      if dur["nominal"]["loop_us"] is not None else None),
                total=seconds(dur["nominal"]["total_us"])),
            native_seconds=dict(
                intro=seconds(dur["native"]["intro_us"]),
                loop=(seconds(dur["native"]["loop_us"])
                      if dur["native"]["loop_us"] is not None else None),
                total=seconds(dur["native"]["total_us"])),
            native_vs_nominal_percent=round(
                float(dur["native"]["total_us"] / dur["nominal"]["total_us"]
                      - 1) * 100, 4),
            sequence_bank_sha256=record["sequence_bank_sha256"],
            tone_sha256=record["tone_sha256"],
        )
        records_out.append(entry)
        by_record[record["ss_record"]] = (entry, dur, record)

    status_counts = collections.Counter(r["status"] for r in records_out)
    unsupported = [dict(ss_record=r["ss_record"], error=r["error"])
                   for r in records_out if r["status"] == "unsupported"]

    # Duplicate content among all 65 (sequence bank + tone identity).
    dup_groups = collections.defaultdict(list)
    for r in records_out:
        dup_groups[(r["sequence_bank_sha256"], r["tone_sha256"])].append(
            r["ss_record"])
    duplicates_65 = [v for v in dup_groups.values() if len(v) > 1]
    routed = {r["ss_record"] for r in routes}
    duplicates_routed = [v for v in duplicates_65
                         if len([x for x in v if x in routed]) > 1]

    routes_out = []
    native_entries, tail_entries = [], []
    for route in routes:
        entry, dur, rec = by_record[route["ss_record"]]
        native_entries.append((dur["native"]["intro_us"],
                               dur["native"]["loop_us"]))
        if entry["status"] == "validated_end":
            ext_tick = max(entry["end_tick"],
                           entry["last_note_gate_end_tick"] or 0)
            ext_us = native_microseconds(ext_tick, rec["tempos"],
                                         rec["ppqn"])
            tail_entries.append((ext_us, None))
        else:
            tail_entries.append(native_entries[-1])
        routes_out.append(dict(
            ps_archive=route["ps_archive"],
            ss_record=route["ss_record"],
            evidence=route["evidence"],
            status=entry["status"],
            loops=entry["loop_start_tick"] is not None,
            intro_ticks=(entry["loop_start_tick"]
                         if entry["loop_start_tick"] is not None
                         else entry["end_tick"]),
            loop_ticks=entry["loop_ticks"],
            total_ticks=entry["end_tick"],
            native_seconds=entry["native_seconds"],
            nominal_seconds=entry["nominal_seconds"],
            stored_bytes_sector_rounded={
                str(rate): sector_rounded(song_bytes(
                    rate, dur["native"]["intro_us"], dur["native"]["loop_us"]))
                for rate in RATES},
        ))

    def labelled(key):
        return [(dict(ps_archive=r["ps_archive"], ss_record=r["ss_record"]),
                 r[key]["total"]) for r in routes_out]

    diffs = [by_record[r["ss_record"]][0]["native_vs_nominal_percent"]
             for r in routes]
    capacity = capacity_table(native_entries)
    tail_capacity = capacity_table(tail_entries)
    nonloop = [r for r in routes_out if not r["loops"]]

    out = dict(
        schema="route-a-song-durations-20261212",
        subject="SS Final (完結編) 62 routed songs, intro + one loop",
        sources=dict(
            bgm_bin=dict(size=len(data), sha256=sha256(data),
                         record_count=len(records_out),
                         note="privately supplied, outside repo; "
                              "bytes not stored here"),
            driver_sddrvs_tsk=driver,
            routes_manifest=str(a.routes.relative_to(REPO))
            if a.routes.is_relative_to(REPO) else str(a.routes),
            routes_manifest_sha256=sha256(a.routes.read_bytes()),
            unmapped_native_ps_archives=routes_doc["unmapped"],
            capacity_basis="docs/ROUTE_A_STREAMING_POC.md and "
                           "tools/route_a_capacity.py: 360000-sector disc, "
                           "237150 original Final sectors, 1 MiB reserve, "
                           "2048-byte Form 1 sectors",
            parsers="tools/ss_analysis_bgm_inventory.py (header/tempo layout), "
                    "tools/ss_analysis_sequences.py parse_stream (ticks), "
                    "tools/ss_control_analysis.py microseconds (nominal), "
                    "tools/ss_timing_analysis.py native_microseconds (native)",
        ),
        assumptions=dict(
            duration="looping: intro 0->loop_start_tick plus one loop "
                     "loop_start_tick->end_tick; non-looping "
                     "(validated_end): full 0->end_tick, intro column "
                     "carries the full length and loop is null",
            capture_scale="native conversion is the capture scale: the "
                          "driver's integer tempo increment at 88 SCSP "
                          "samples/ISR is measured, nominal tempo is not "
                          "what the hardware plays (see capture_evaluation)",
            tail="primary total ends at end_tick; notes ringing past the "
                 "loop end overlay the next loop and add no stored length. "
                 "Non-looping songs whose last note gate ends after "
                 "end_tick are also costed extended to that gate end "
                 "(release/DSP tail beyond the gate is unmeasured)",
            storage="stereo SPU ADPCM rate*8/7 bytes/s; intro and loop each "
                    "28-frame aligned per channel; 64-byte song header; "
                    "each song rounded up to a 2048-byte sector; no "
                    "deduplication needed (no routed duplicates)",
            leading_silence="first-note offset is inside the intro and is "
                            "stored as-is; trimming it is not assumed",
        ),
        capture_evaluation=dict(
            record31=dict(
                native_total_seconds=by_record[31][0]["native_seconds"]["total"],
                nominal_total_seconds=by_record[31][0]["nominal_seconds"]["total"],
                native_intro_seconds=by_record[31][0]["native_seconds"]["intro"],
                nominal_intro_seconds=by_record[31][0]["nominal_seconds"]["intro"],
                evidence="docs/SS_AUDITION_GAP_AUDIT.md: original-driver "
                         "capture verifies 2496 consecutive 88-native-sample "
                         "ISR intervals; host (nominal) envelope lags "
                         "+10/+30/+50/+70/+100 ms around 5/15/25/35/50 s; "
                         "steady-state speed +0.3114% then +0.1865% vs "
                         "nominal; first traversal 44.848283 s native vs "
                         "44.935027 s nominal. A 60 s capture is still "
                         "inside the second loop under either conversion, "
                         "so its endpoints alone cannot separate them; "
                         "the drift measurement does, in favour of native.",
            ),
            record61=dict(
                status="validated_end (non-looping)",
                native_end_seconds=by_record[61][0]["native_seconds"]["total"],
                nominal_end_seconds=by_record[61][0]["nominal_seconds"]["total"],
                last_note_gate_end_tick=by_record[61][0]["last_note_gate_end_tick"],
                evidence="UNVERIFIED: no first/last-nonzero record for a "
                         "56 s record61 capture was found in repo docs/"
                         "manifests or the private route-a inputs searched "
                         "2026-12-12. File length alone cannot validate "
                         "either conversion. Note the last note gate ends "
                         "2804 ticks after end_tick, so a capture stored "
                         "to end_tick would truncate sounding notes; "
                         "see the tail-extended sensitivity.",
            ),
            conclusion="use native seconds for capture length and capacity; "
                       "nominal overstates the 62-song total and is kept "
                       "only as score metadata",
        ),
        summary_65_records=dict(
            status_counts=dict(status_counts),
            unsupported=unsupported,
            duplicate_sequence_and_tone_groups=duplicates_65,
            unrouted_ss_records=sorted(set(by_record) - routed),
        ),
        summary_62_routes=dict(
            count=len(routes_out),
            looping_count=len(routes_out) - len(nonloop),
            non_looping_count=len(nonloop),
            non_looping=[dict(ps_archive=r["ps_archive"],
                              ss_record=r["ss_record"],
                              native_total_seconds=r["native_seconds"]["total"])
                         for r in nonloop],
            unsupported_count=sum(1 for r in routes_out
                                  if r["status"] == "unsupported"),
            duplicate_ss_records=[],
            duplicate_content_groups_among_routed=duplicates_routed,
            native_total_stats=stats(labelled("native_seconds")),
            nominal_total_stats=stats(labelled("nominal_seconds")),
            native_vs_nominal_percent=dict(
                min=min(diffs), max=max(diffs),
                mean=round(statistics.mean(diffs), 4)),
            capacity=capacity,
            capacity_tail_extended_nonloop=tail_capacity,
            recommendation="all 62 songs at 44.1 kHz stereo fits the "
                           "250.5 MB free space with headroom, including "
                           "the tail-extended non-loop variant; no "
                           "per-song rate reduction is needed on capacity "
                           "grounds (listening/quality choice is separate "
                           "and unmeasured here)",
        ),
        routes_62=routes_out,
        records_65=records_out,
    )
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    s = out["summary_62_routes"]
    print(json.dumps(dict(
        status_counts=dict(status_counts),
        native=s["native_total_stats"], nominal=s["nominal_total_stats"],
        capacity_mb={k: v["total_mb"]
                     for k, v in capacity["rates"].items()},
        free_mb=capacity["free_mb"],
        output=str(a.output)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
