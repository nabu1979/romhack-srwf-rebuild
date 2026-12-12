#!/usr/bin/env python3
"""Route A (stereo SPU ADPCM streaming) disc-capacity arithmetic.

Every input number below is either a CD/SPU format constant or a value read
from this repo's own manifests/docs; the source of each disc figure is named
in DISC_SOURCES.  Track durations are NOT in the repo (no intro+loop length
table exists in manifests/ or docs/ as of 2026-12-12), so duration is an
explicit sensitivity parameter, never a hidden constant.

Format constants
----------------
* SPU ADPCM block: 16 bytes carry 28 samples of one channel
  (2 header bytes + 14 nibble bytes).  Stereo therefore costs
  rate * 2ch * 16/28 = rate * 8/7 bytes/second.  There is no extra
  per-block overhead beyond the 2 header bytes already counted.
* SPU voice sample rate = 44100 * pitch / 0x1000, pitch is 14-bit.
  22050 Hz -> pitch 0x800 exact, 44100 Hz -> 0x1000 exact,
  32000 Hz -> pitch 2972 -> 31998.34 Hz (-0.09 cent, inaudible).
* CD: 75 sectors/second, raw sector 2352 bytes.  An 80-minute disc is
  360000 sectors.  Mode 2 Form 1 (the form every data sector in both
  games uses; see tools/xa_sector.py) carries 2048 user bytes/sector,
  i.e. 737,280,000 user bytes over 80 minutes -- this is the "700 MB"
  class figure.  Mode 2 Form 2 carries 2324 user bytes/sector but has
  no ECC; it is reported only as an option, not the baseline.
* PS1 CD read speed 2x = 150 sectors/second = 307,200 user bytes/second
  in Form 1.  Seek time is not modelled (image-dependent, unmeasured).
"""
import argparse
import json
import math

SECTORS_80MIN = 80 * 60 * 75            # 360000
RAW_SECTOR = 2352
FORM1_USER = 2048
FORM2_USER = 2324
CD_2X_SECTORS_PER_SEC = 150

# Disc geometry from repo records (original, pre-modification images).
# F: tools/psf_trial_media.py fixes TOTAL=228064 sectors for the exact
#    original disc (SHA-pinned) and CDDA starting at LBA 214414; the
#    frozen trial raw is the same 228064 sectors / 536,406,528 bytes
#    (manifests/battle-skip06-trial01-drive.json).
# Final: trial raw 574,139,664 bytes = 244107 sectors
#    (manifests/final-prologue01-trial01-drive.json) minus 6957 inserted
#    sectors (manifests/final-prologue-runtime-20261105.json)
#    = 237150 original sectors.
# Original BGM archive sizes: F BGM.BIN 13,831,376 bytes
#    (docs/CODEX_HANDOFF.md input record), Final F_BGM.BIN 16,716,164
#    bytes (manifests/final-inputs-20261103.json).
DISCS = {
    "F": dict(original_sectors=228064, bgm_archive_bytes=13_831_376,
              routed_tracks=57),
    "Final": dict(original_sectors=237150, bgm_archive_bytes=16_716_164,
                  routed_tracks=62),
}
RATES = (22050, 32000, 44100)


def adpcm_bytes_per_second(rate):
    """Stereo SPU ADPCM bytes/second at the given per-channel rate."""
    return rate * 8.0 / 7.0


def spu_pitch(rate):
    pitch = round(0x1000 * rate / 44100)
    return pitch, 44100 * pitch / 0x1000


def sectors_for(user_bytes, user_per_sector=FORM1_USER):
    return math.ceil(user_bytes / user_per_sector)


def track_bytes(rate, seconds):
    """One track, intro+one loop, block-aligned per channel, plus the
    per-track index/header allowance used in the totals below."""
    blocks = math.ceil(seconds * rate / 28)
    return blocks * 16 * 2


def free_sectors(disc, reclaim_bgm_archive=False, reserve_bytes=1 << 20):
    d = DISCS[disc]
    free = SECTORS_80MIN - d["original_sectors"]
    if reclaim_bgm_archive:
        free += sectors_for(d["bgm_archive_bytes"])
    free -= sectors_for(reserve_bytes)  # resident+index+wrapper allowance
    return free


def breakeven_avg_seconds(disc, rate, tracks=None, **kw):
    tracks = tracks or DISCS[disc]["routed_tracks"]
    budget = free_sectors(disc, **kw) * FORM1_USER
    return budget / tracks / adpcm_bytes_per_second(rate)


def total_mb(rate, tracks, avg_seconds):
    return track_bytes(rate, avg_seconds) * tracks / 1e6


def load_seconds(user_bytes, user_per_sector=FORM1_USER):
    """CD 2x transfer time only; seek and contention excluded."""
    return sectors_for(user_bytes, user_per_sector) / CD_2X_SECTORS_PER_SEC


def report():
    out = {"sectors_80min": SECTORS_80MIN, "discs": {}, "rates": {}}
    for name, d in DISCS.items():
        free = free_sectors(name)
        free_reclaim = free_sectors(name, reclaim_bgm_archive=True)
        out["discs"][name] = dict(
            original_sectors=d["original_sectors"],
            original_minutes=round(d["original_sectors"] / 4500, 2),
            routed_tracks=d["routed_tracks"],
            free_sectors_form1=free,
            free_user_mb=round(free * FORM1_USER / 1e6, 1),
            free_user_mb_reclaim_bgm=round(free_reclaim * FORM1_USER / 1e6, 1),
            free_user_mb_form2=round(
                (SECTORS_80MIN - d["original_sectors"]) * FORM2_USER / 1e6, 1),
            breakeven_avg_seconds={
                str(r): round(breakeven_avg_seconds(name, r), 1) for r in RATES},
            breakeven_avg_seconds_reclaim_bgm={
                str(r): round(breakeven_avg_seconds(
                    name, r, reclaim_bgm_archive=True), 1) for r in RATES},
        )
    for r in RATES:
        pitch, actual = spu_pitch(r)
        out["rates"][str(r)] = dict(
            bytes_per_second=round(adpcm_bytes_per_second(r), 1),
            spu_pitch=pitch, actual_rate=round(actual, 2),
            mb_per_track_minute=round(adpcm_bytes_per_second(r) * 60 / 1e6, 3),
            totals_mb_60_tracks={
                str(s): round(total_mb(r, 60, s), 1)
                for s in (60, 75, 90, 105, 120)},
            head_2s_load_seconds=round(
                load_seconds(adpcm_bytes_per_second(r) * 2), 2),
            full_90s_track_mb=round(track_bytes(r, 90) / 1e6, 2),
            full_90s_load_seconds=round(load_seconds(track_bytes(r, 90)), 1),
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    r = report()
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        for name, d in r["discs"].items():
            print(f"{name}: original {d['original_sectors']} sectors "
                  f"({d['original_minutes']} min), free to 80min "
                  f"{d['free_sectors_form1']} sectors = {d['free_user_mb']} MB "
                  f"Form1 user bytes (1MiB resident reserve deducted); "
                  f"reclaiming original BGM archive -> "
                  f"{d['free_user_mb_reclaim_bgm']} MB; Form2 option "
                  f"{d['free_user_mb_form2']} MB")
            print(f"  breakeven avg intro+loop seconds/track "
                  f"({d['routed_tracks']} tracks): {d['breakeven_avg_seconds']} "
                  f"reclaim: {d['breakeven_avg_seconds_reclaim_bgm']}")
        for rate, d in r["rates"].items():
            print(f"{rate} Hz: {d['bytes_per_second']} B/s stereo, pitch "
                  f"{d['spu_pitch']} (actual {d['actual_rate']} Hz), "
                  f"{d['mb_per_track_minute']} MB/track-minute, "
                  f"60-track totals MB {d['totals_mb_60_tracks']}, "
                  f"2s head load {d['head_2s_load_seconds']}s, "
                  f"90s track {d['full_90s_track_mb']} MB / "
                  f"{d['full_90s_load_seconds']}s CD transfer")
