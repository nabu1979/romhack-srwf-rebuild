# Recovery of the new canonical F candidate

This is a new reconstruction, not recovery of the missing unpublished 92-file
set. The saved historical runtime/converter source locks remain unchanged.
Historical whole-cache equality failed for 51 successful registrations after
rebuilding on this executor; 14 DSP-blocked registrations matched exactly.
Success-report JSON serializes an unsorted filesystem enumeration. That is a
demonstrated portability defect, but unavailable old report bodies mean it is
not proof that ordering was the only historical difference.

## Fixed authority

`frozen-catalog-authority/CANDIDATE_MANIFEST.json` has SHA-256:

```
2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab
```

It binds every final file of all 65 registration caches: 1,186 files, 65 profiles,
51 staged VABs, and 126 encoded streams. It also binds the exact authored
admission/audit code, prior source/evidence identities and original input hashes.
The accompanying `FROZEN_BATCH_EVIDENCE.json` is a finite authored historical
stage report, not musical data. Its timing/path strings must be preserved as
historical evidence, not represented as a new run's measurements.

The manifest's `report_transformations.before_sha256` values describe the first
reconstruction's unsorted reports. They are NOT future regeneration targets.
Final per-file hashes, including deterministically sorted report metadata, are
the targets. The frozen manifest is copied verbatim, never regenerated or
resealed to accommodate a discrepancy.

## Source and input prerequisites

1. Restore the explicitly allowlisted new authored payloads to their recorded
   workspace-relative paths, preserving this directory's name and layout.
2. Restore the 117 published dependencies from `RESTORE_SOURCE_MAP.json`, pinned
   to repository `nabu1979/romhack-srwf-rebuild` commit
   `11aa48f1be83cddcd5585bd24e0b612d1bf746a1`. Check both byte count/SHA-256 and
   Git blob SHA-1. A file mirror or checkout is not automatically the required
   workspace alias layout; honor every `restore_path`.
3. Privately supply the two original SS F files under
   `srwf-recovery/private/ss-recovered/inputs/ss-f/files/`:
   - `BGM.BIN`: `97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131`
   - `SDDRVS.TSK`: `59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`
4. Use Python 3.12.14 and NumPy 2.3.5 as tested. The original converter explicitly
   requires the latter version. Do not run Python with `-O`, `-OO`, or a nonempty
   `PYTHONOPTIMIZE`; admission, audit and recovery fail closed under optimization.

No prior generated cache, PS original, BIOS, emulator, media image, old resident
binary or source-reference core is required to regenerate these candidate data.
Host/MIPS/game tests are separate consumers with their own prerequisites.

## Original-only recovery

From the restored workspace, with a fresh absolute output path:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 \
  srwf-recovery/private/reconstruction-v5/restore_frozen_candidate.py \
  --manifest-sha256 2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab \
  --out /absolute/fresh/private-recovery-output --jobs 4
```

The runner verifies the untouched source locks and originals, invokes the saved
original-only converter, and retains its actual exit/log. Only its specifically
known full-record equality rejection is handled as a separate reconstruction
boundary; other failures stop. The new path then:

- Verifies all fresh stage results against saved stage semantics, ignoring only
  elapsed times and traceback strings; actual new metadata is retained separately.
- Copies every generated record and sorts only `compile-report.json`'s `files`
  object member order. Its parsed JSON must remain equal.
- Requires every final record file to match the fixed new authority exactly.
- Restores the fixed historical batch report separately from the new run report.
- Recreates the independent audit: 62 original sample-cache hashes, 65 final
  sample hashes, 65 source metadata blobs, two canonical descriptor hashes and
  all declared registration/note counts. The audit JSON must match its frozen hash.
- Re-runs the original 12 RR0 gate-lowering and 10 profile/admission tests.
- Calls the frozen `verify_candidate(path, expected_manifest_sha256)` before
  completion. Both the runtime-70 and converter-45 source closures are checked.

For explicit reuse of a previous authenticated original-only regeneration, add
`--generated /path/to/generated-converter`. That mode is recorded and must not
be called a fresh original-only build. It still checks every final candidate byte.

## Consumer contract

Use the restored `candidate/cache` only after `verify_candidate` succeeds for the
exact authority hash above. Call it again after testing. Do not redirect or
weaken the historical `verify_cache` guard and call it a pass.

The audit's descriptor directory is not separately listed as cache data in the
manifest. Consumers must independently check `all65_assets.c`, canonicalized
`streams.S`, and all 65 metadata blobs against the saved runtime golden hashes
before and after use. The catalog runner does this. Native host, clock cadence,
ABI, allocation competition, full game behavior and audio acceptance remain
separate gates; 14 live DSP bus 2/4 refusals and record 9's conditional timing
assumptions are not removed.

## Private-output boundary

Never publish the recovery output directory. `original-regeneration/`,
`candidate/cache/` and `candidate/evidence/descriptors/` contain private original
or music-derived data. Only an explicit authored-source and bounded metadata
allowlist may be proposed for external saving. An internal source manifest is
not permission to publish it.
