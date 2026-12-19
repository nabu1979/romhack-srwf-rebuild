# DSP2 diagnostic and clock-candidate source checkpoint

Source-only continuation of main `f48eaaec7ee2be2d54663142528b160395554387`.
For the live project decision, see [MUSIC_STATUS](../../docs/MUSIC_STATUS.md).
This immutable bundle preserves bounded evidence, not completed whole-F quality.

## Results and boundaries

- The checked DSP2 matrix is a conditional diagnostic backend, not a change to default51/14 admission. Actual matrix/dry record10 captures, dry fade-to-zero, replay and next-cue8 progress, then unchanged-baseline return/close are documented in the [finite result](files/srwf-recovery/private/family-pack-work/dsp2-solution/candidate-stage/GUI_RUNTIME_RESULT.md). [Comparison](files/srwf-recovery/private/family-pack-work/dsp2-solution/candidate-stage/DSP2_AUDIO_COMPARISON.md) retains unfavorable envelope correlations and clock/phase uncertainty. Neither listening acceptance nor battle SE/voice coexistence nor physical retirement is established.
- Clock scout[v3](files/srwf-recovery/private/family-pack-work/lfo/clock-scout-v3/RUNTIME_RESULT.md) and[v4](files/srwf-recovery/private/family-pack-work/lfo/clock-scout-v4/RUNTIME_RESULT.md) closed safely through an unchanged baseline. They did not qualify the required timing. Their source/reviews do not authorize a production clock.
- Fixed-three-phrase capacity/routing audits are preserved as design evidence only. Shared native SE-cache and contiguous capacity constraints remain. The unfinished generator and generated phrases are excluded. PMON arithmetic screening is not an adopted implementation.

## Recover sources, not media

Restore the prior family checkpoint and its pinned33/106 dependencies first. This bundle references383 inherited paths and one additional published DSP parser. Modified source is represented by exact, hash-bound unified diffs; byte-identical copies are aliases, not duplicated repository files.

```
python restore_sources.py --bundle THIS_BUNDLE --manifest-sha256 EXPECTED_SHA256 \
  --base-workspace VERIFIED_FAMILY_RESTORE --repository CHECKOUT_AT_f48eaaec \
  --out FRESH_WORKSPACE
```

`BASE_SOURCE_REFERENCES.json` pins the dependencies. `SOURCE_TRANSFORMS.json` binds every diff base/result and alias. `CHECKPOINT_MANIFEST.json` covers all payloads except itself. The installer verifies every input/result before writes, applies patches with exact context (no fuzz), refuses collisions and requires a fresh destination. It does not modify the prior workspace.

The small restored C calculator test and pure PMON tests need no game data. Certificate24+24 tests require authenticated original PS/SS-derived inputs, while link/loader/native/audio procedures additionally require their documented generated assets and pinned toolchain. Those materials are not supplied here. The source-only smoke test does not repeat the65-record or game tests and does not claim them freshly rerun.

## Exclusions

No raw game image, BIOS, ROM/SSF, score/profile arrays, audio, generated media/binaries, raw RAM, copied emulator source or credentials. Finite JSON reports contain metric values and identities, not substitute assets. References to private GUI working files identify historical evidence; raw GUI working state is not needed for restore and is excluded.
