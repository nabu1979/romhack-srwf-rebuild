# Original-input converter recovery (current conditional candidate)

Purpose: recreate the existing conditional v4 candidates from the two original
SS F input files, without supplying old generated sample/stream/profile caches,
PS originals, BIOS, compiled tools, SSF core or game media. This is separate from
the immutable 43-file current-runtime checkpoint. Nothing here authorizes export
of original or music-derived data, or changes the accepted game build.

The authored converter implementations are not rewritten. A small new runner
copies its positive source closure into a fresh isolated workspace, authenticates
and copies the two originals locally, then calls the existing diagnostic sample
converter for each registration. It recreates the unchanged cache format required
by `common_pipeline.verified_sample_cache`, runs the original v4 `run.py` and
`record9.py`, and compares every generated record file against fixed SHA roots.
The old source branches and all RR0 eligibility, contract, lowering and bundle
checks remain unchanged. Expected diagnostic sample refusals 7/8/61 are retained;
the existing explicit high-key/zero-LEA/pingpong paths handle them in v4.

The original RR0 helper checks a nine-file source manifest closure, including
three small historical result/log payloads. They total only 7,647 bytes, so they
are retained rather than weakening that guard or creating a replacement API.
The lowering helper additionally checks its original manifest and compiler source;
the entire old lowering research stage is not required. Its unchanged synthetic
unit tests and the RR0 profile refusal tests are rerun. Historical whole-stage
resealing entry points are not invoked and are not claimed to have passed.

## Restore and run

Restore every `SOURCE_LOCK.json` path using the new positive checkpoint payload
and the exact published-main references in the dependency map. This includes the
latest byte-identical loop, pitch, envelope, velocity and special-sample sources
already present in the earlier published 95-file checkpoint. Verify all hashes.
Place the original files at:

- `srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN`
- `srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK`

Use the existing Python 3.12 / NumPy 2.3.5 environment; no new installation:

```sh
PYTHONDONTWRITEBYTECODE=1 python srwf-recovery/private/astra-common-converter/checkpoint-v2-work/converter-current/run.py \
  --out /absolute/fresh/private/output --jobs 4
```

`--jobs` is 1–4, default 2; only the independent sample conversions are parallel.
The output must not already exist. The script never overwrites source stages or
old outputs. All original copies, generated private tables/music/cache, test logs
and reports remain under the explicit fresh output. Do not archive that output.
The code's `SOURCE_LOCK` anchor is an integrity identity, not protection against
an attacker who can rewrite both code and anchor.

## What successful regeneration means

The intended equality target is all 65 complete record file sets, including
samples, first/steady streams where present, 65 profile C files, and 51 staged
VAB headers. The 14 active source DSP buses 2/4 refusals remain explicit; source
bus 1 retains the existing EON approximation. Record 9 still uses the declared,
unmeasured 735-sample minimum callback / 1,470-sample displacement contract and
fastest-linear forced-stop release policy. No note is silently dropped, pitch
clamped, rejected profile admitted, or unsupported DSP marked complete.

This is deterministic candidate asset regeneration, not correct source-to-target
audio, hardware scheduling, native allocator/SE coexistence, title/cue mapping,
final game media or real playback acceptance. Full runtime tests remain in the
separate current-runtime checkpoint and consume the regenerated assets.

## Payload boundary

Only a positive allowlist may be copied. Never copy this directory recursively:
`generated/` contains original and music-derived bytes. `discover_local.py` and
`prepare_lock.py` are local preparation tools, not restoration dependencies.

## Verified result

The isolated original-only run passed: 65 profiles, 126 encoded first/steady
streams, 51 VABs, 268,911 layer notes, and **all 1,186 record files byte-identical**
to the fixed v4 result (including compile reports and RR0 certificates). It used
47 source/lock files plus the original two inputs and generated its own cache;
no prior output/cache was supplied. Runtime: 417.833 seconds with four sample
workers. Original RR0 lowering 12 tests, profile 10 tests, and the new entry
contract 5 groups passed. The source conversion cache reproduced 62 successes
and the same three explicit diagnostic refusals. Original inputs and the
immutable runtime43 manifest/all42 payloads were rechecked after completion.

The outer positive checkpoint has 23 payload files plus its manifest. Existing
28 published-main content references are restored separately, not duplicated.
External save/commit/upload remains unperformed and requires separate scope
approval. `verification.json` is finite owned aggregate evidence; raw run logs
and private generated outputs are deliberately excluded.
