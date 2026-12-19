# Recovery / reproducibility boundary

This checkpoint contains authored converter source and finite diagnostic evidence only. It is not a media release or authorization to upload anything. Original media, BIOS, extracted input bytes, source/derived PCM/ADPCM, generated profile arrays/VAB/score streams, SSF images, register captures, binaries and caches remain excluded.

Restore paths beneath the same workspace layout:

- `srwf-code-recovery/tools` / `driver`: unchanged prerequisite source from the main7daa5e76-based recovery, with exact dependency hashes in `CHECKPOINT_MANIFEST.json`.
- `srwf-recovery/private/astra-common-converter`: this authored stage, paths exactly as listed in the manifest.
- User-owned private inputs must be locally present at `srwf-recovery/private/ss-recovered/inputs/ss-f/files/{BGM.BIN,SDDRVS.TSK}`. SS executable `0` is additionally needed for source-reference construction. Source hashes are enforced. Do not substitute another revision.
- Oracle/reference tests additionally require the already approved `ssfplay_tools` commit a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d, restored/verified against its existing139-blob manifest, and the unchanged local harness. It is not embedded in this checkpoint.
- Existing Python, NumPy, SciPy, cc/g++ and Zig are used; no installation was performed. Actual PS playback needs existing standard DuckStation and user-provided media/BIOS, not an emulator modification.

Full asset regeneration, fresh output directory, without relying on previous generated sample cache:

```
python srwf-recovery/private/astra-common-converter/run_batch.py \
  --mode candidate --special-candidates --prove-unused-effects \
  --out srwf-recovery/private/astra-common-converter/NEW-private-output
```

`--reuse-samples` is optional and requires the frozen previous65 dry-build cache plus its report; all62 unchanged banks and their source geometries are checked. It is not a substitute for the private original inputs. Candidate generation does not select a quality policy or implement the pending RR0/LFO/DSP runtime.

The exact semantic-only mode uses `--mode velocity` (which also enables the conservative never-enabled-LFO proof) without special candidates. It deliberately retains old envelope/LFO approximations and refusals.

`test_pipeline.py` is a strict regression against the prior9 generated profiles/VABs and therefore requires their private frozen output. `verify_candidate_assets.py` and `verify_profiles.py` run against documented checkpoint output directory names; no paths are silently inferred from titles. See `REVIEW.md` for results and unresolved limits.

Source checkpoint excludes ongoing `runtime_rr0/`, future LFO runtime and `record61-native-trial/` work. Their results must receive new manifests after they are stable. No external save, publish, commit or upload was performed here.
