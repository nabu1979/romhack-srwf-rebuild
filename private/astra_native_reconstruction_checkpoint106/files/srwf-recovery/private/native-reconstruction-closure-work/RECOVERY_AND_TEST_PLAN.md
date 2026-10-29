# Offline next-closure draft: recovery and remaining gates

This is a frozen **local source-save candidate**, not authorization to publish.
Keep the approved33 checkpoint immutable. Final32 dry and full65 model outcomes
are reconciled; remaining whole-F integration gates are in NEXT_REQUIREMENTS.md.

## Trust anchors and offline source clone

Use an already available authenticated repository/mirror. These instructions do
not download, clone online, install software or publish anything.

- Published dependency tree: `11aa48f1be83cddcd5585bd24e0b612d1bf746a1`.
- Approved33 commit: `72fb1b91eae322e7c5de8de0368c6cb627a52c9d`.
- Approved33 manifest: `dc983d57361b4770702286049c1184f82b02f29b16cdb5c4d4947ed6ca2a90dd`.
- The new manifest SHA256 must be supplied from the eventual approved exact set;
  no draft hash is an approval. Both restorers are offline, fail-closed, positive
  path/hash allowlists. Published aliases also check Git blob SHA1.

```sh
# CP is the saved private/astra_f_common_reconstruction_checkpoint33 directory.
# REPO contains the pinned historical source files, not generated music.
# BUNDLE is this next closure; OUT must initially not exist.
python "$CP/files/srwf-recovery/private/reconstruction-v5/restore_sources.py" \
  --checkpoint "$CP" \
  --manifest-sha256 dc983d57361b4770702286049c1184f82b02f29b16cdb5c4d4947ed6ca2a90dd \
  --repository "$REPO" --workspace "$OUT"
python "$BUNDLE/files/srwf-recovery/private/native-reconstruction-closure-work/install_overlay.py" --bundle "$BUNDLE" \
  --manifest-sha256 "$APPROVED_NEW_MANIFEST_SHA256" \
  --checkpoint33 "$CP" --repository "$REPO" --workspace "$OUT"
```

The second script consumes CHECKPOINT_MANIFEST.json; its externally supplied
SHA256 binds the exact file set. Never reinterpret a prior approved manifest. It verifies all149 inherited sources before overlaying
new sources and explicit native/src aliases. It never requires a copied551-file
workspace. Duplicate payloads have explicit restore aliases.

## Required private/external inputs — intentionally not bundled

1. Original SS F `BGM.BIN` and `SDDRVS.TSK` at the checkpoint33 contract paths;
   hashes are in FROZEN_RECOVERY.md and the frozen source lock.
2. Original PS F `BGM.BIN` and `SLPS_017.27` at
   `reconstruction-v5/mapping-inventory/inputs/ps-f/files/`; hashes:
   `300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb` and
   `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
3. For media only, original BIN536406528B / SHA256
   `4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25`
   and exact two-track CUE; alternatively privately supplied original CHD plus
   unchanged libchdr at the extractor's declared path. libchdr upstream commit
   `47d794151b2b64f6aba60304e6480f4f5a2bc24b`; local tested library hash is in RECOVERY.json.
4. Python3.12.14/NumPy2.3.5 for frozen converter recovery, SciPy for new audio
   analysis; a C/C++ toolchain, binutils, and exact Zig0.16.0 binary at the frozen
   source-lock path/hash. None of their binaries/upstream code are in this capsule.
5. Optional SS31 original-driver reference: private original file0 (SHA256
   `a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409`),
   verified ssfplay_tools commit `a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`,
   all139 blobs checked against the restored published source manifest, LinuxLP64
   C/C++/zlib tooling. Upstream code is not supplied. Extractor's hard-coded old
   workspace root is changed only in the draft copy to a relative private root.
6. Optional audio comparisons require privately supplied exact source/reference
   WAVs plus newly recorded DuckStation WAVs. Hash-only provenance does not supply
   PCM and does not establish missing old-v5 source identity.

These are dependencies, not missing authored source silently assumed available.
No raw RAM/savestate, BIOS, screenshot, PCM, VAB, generated score/profile/sample
array, media or credentials may enter the source-save set.

## Native regeneration sequence

1. Follow checkpoint33 `FROZEN_RECOVERY.md` and run restore_frozen_candidate.py from
   unchanged original SS files. Require candidate authority
   `2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab`.
   Place the verified generated `candidate/` at the native consumers' exact
   `reconstruction-v5/canonical-candidate-v3/` path. Do not claim reuse is a fresh
   original-only regeneration. All generated content stays private.
2. Run the restored native-reconstruction-closure-work/replay_native_builds.py
   with `--workspace "$OUT"`. It builds full65, compact31 and diagnostic32 into
   fresh sibling folders (the original builders' fresh-output guards remain).
   It requires core hash equality to saved evidence, verifies all31 generic
   objects against the fresh full65 objects, then installs generated outputs only
   into the source-clone test directories. The saved build report is retained as
   saved-build-evidence.json; build.json is the genuinely fresh run report.
   No native binaries may already exist in the clone. This avoids the otherwise
   real collision between restored helper/evidence directories and a fresh-only
   builder. This orchestration is source-reviewed, not yet run with fresh private
   originals in the source-only smoke clone.
3. Run effect_diagnostic.py with a fresh private output directory. Require all51
   canonical VHs unchanged under both policies,13 bus4 pairs and record10 bus2
   refusal. Consumers require generated-v2; preserve existing historical evidence
   before installing fresh outputs to that exact private location.
4. Run each compact prepare_media.py without raw media first. It authenticates
   PS originals, binds the full640B index and checks capacity. Optional full BIN
   construction requires explicit original `--raw` and `--cue`; no upload.
5. Run test_final_abi.py for full65/compact31; test_linked.py boot for compact31/32;
   test_lifecycle.py for31 and test_lifecycle32.py for32; test_vm_extensions.py;
   each exact-final test_final_loader.py; then32 test_pair_binding.py after both
   local media exist. The old31 ten-callback first-note assertion is not valid
   for32; preserved initial failure and the score-tick480 correction are explicit.
6. Run test_full65_boot.py separately. The initial200M cap timeout is **not PASS**.
   The separate2B finite run must retain its actual terminal result. Neither model
   implies physical CPU timing, full65 media layout or audible acceptance.
7. To reproduce native-budget64, first run frozen catalog-tests/run.py into fresh
   catalog-tests/run-02-nominal. This creates the90 host objects and callback
   reference JSON required by native-budget-regression/run.py; those generated
   objects are intentionally not source payloads. Then run the budget test and
   require exact rows equal to the baseline. Canonical admission still51/14.

## Source-only and original-dependent test separation

A fresh offline clone was restored without any original/media/PCM/toolchain.
Native build/test modules imported; frozen70-source lock verified. The synthetic
suite passed:10 effect routing +3 audio protocol +15 phrase +11 inventory tests.
This is source/import/finite synthetic validation, **not** a fresh native compile
or original-dependent converter/integration/audio run.

With private originals provided, rerun original-dependent phrase/inventory tests
and verify parser Git blobs against the minimal restored remote-tree subset.
A long source phrase shortlist is evidence, not a silently adopted cue map.

For isolated SS31 reference, restored published build_ssf_reference.py,
ssf_reference_harness.cpp, ss_build_source_reference.py and ssf_reference_plan.py
provide the known source path. Verify upstream139 blobs before building; build
harness against the same17 core objects with upstream include/ and src/ headers.
Run ss_build_source_reference.py from the private SS31 recovery working directory
with original inputs and the pinned music-trial manifest in its srwf-work tree;
create positive_full.bin with `ssf_reference_plan.py --probe` (no --dry), then
harness input.ssf plan.bin output.wav metadata.json60. Do not request register CSV.
Run verify_reference.py and compare resulting60s WAV SHA256 against the published
music-trial reference. Reference RAM/plan/audio and register observations stay
private, outside this source closure. Exact historical WAV hash equality is not
historical executable identity or current reconstructed PS acceptance.

## Current remaining gates and wording

Final32 dry capture includes more than60s music and own clock.loops=2/fault=0.
The full65 synthetic init returned1 after857061594 instructions with zero load
hazards; the initial200M cutoff remains a failed finite limit, not a pass. These
are not whole65 audio acceptance or console timing. The user's next deliverable
is one whole-F replacement naturally heard through existing SoundTest, not a
separate menu/renderer/access feature or many small audition requests. Follow
NEXT_REQUIREMENTS.md for route evidence, full65 media capacity, record10 DSP2,
record9 timing and record14 fast-LFO gates.

Use **実ゲーム / 実録音（DuckStation）**. No physical PlayStation was tested.
31/32 PS14 technical routing must never become a formal title match by index.

## Deliberately omitted large mapping report

The deterministic1,383,809B PHRASE_EVIDENCE.json is not bundled. Its exact SHA256
and regeneration command are in PHRASE_REPORT_IDENTITY.json. The source, tests,
shortlist and454-witness audit result are supplied; regenerating the full witness
locator report requires private originals. No full report or formal map is
claimed supplied/adopted by this capsule.
