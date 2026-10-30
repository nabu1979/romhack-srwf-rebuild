# Fixed1760 + bounded RR0 lifecycle: one merged source checkpoint

Source-only continuation of main `b67c24980918225e235b6ef48e0a32914b12be1c`.
This ONE local candidate supersedes the unapproved105-operation proposal; it is
not approved or published. The former candidate remains byte-exact privately.
For current project scope see [MUSIC_STATUS](../../docs/MUSIC_STATUS.md).

## Coherent loss protection, not blanket acceptance

The earlier fixed1760 generator/routing/independent-review, finite allocator and
A/B/C direct emulated-SPU witness are preserved. Three derived programs17/18/19
had pitch1760, correct start addresses and short address advancement/Sustain.
The mixed capture did not isolate an improvement. The later standalone exact-
bend/held-PLFO model supports improved time-varying spectrum (.446/.448/.439 to
.941/.942/.957), with additional1.39/1.89/1.18dB band-power loss. These are model
and finite route results, not subjective fidelity, full gate/release or all-F.

The sealed [RR0 source snapshot](files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/source-snapshot-20261030/hygiene.md)
adds273 authored source/report files (1,524,091 input bytes), pinned by
`RR0_SEALED_INVENTORY.json` and file-set SHA256
`ecf27a96d14b6985334516c43405ccc97781a2addc69c78631cbee24d141fe92`.
Byte-identical paths are aliases; exact versioned diffs reduce repetition without
losing either result identity. Current unsealed capability-registry/bus4/mapping
work is excluded. Historical pending105 wording remains chronology, not a second
approval request or authority to publish this merged set.

## RR0 media01–05: final bounded outcome and failure history

Read the [source-safe outcome summary](files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/source-snapshot-20261030/gui-summary.md)
and [final No17 outcome](files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-05/05-no17-outcome.md).
Media01 exposed native ENVX snapshot bookkeeping;02 exposed stale quiet after
legal SE reallocation;03 lacked MAIN progress for deferred cleanup. Causal local
fixes and negative regressions are preserved.04 replay passed but a later native
transition timed out; its exact cause was not established.05 added aggregate
diagnostics, not a declared musical-data/gating change.

Media05 observed initial RR0 consumption/natural release, one fade, gen2 same-cue
replay, old-bank retirement/custom teardown and native-playing state after one
actual No17 Play. Final old-gen dirty/tracked/force0, RRA pin0/errors0 and MAIN
ready/closed/unpinned each2 were observed. MAIN/tail advanced803 in the next
bounded interval while custom-source updates remained constant. Corrected
generic_pending0/native_busy1 supersedes an earlier shifted transcription;
historical last_blocked is not a current pending request. Some initial UI pauses
did not freeze the guest, so those elapsed-time windows are not qualified.

This is a bounded lifecycle/native-state progress PASS, **not audible No17**, all65,
whole-song/loop, subjective quality, arbitrary SE/voice, hardware, timing/WCET or
production acceptance, and not proof that04's unexplained timeout is repaired.
Each trial returned to unchanged cold-booted baseline and closed. Default51/14
admission remains unchanged. The RR0 certificate covers record9's two qualified
tuples, not arbitrary release/noise/sample/ADSR. [Current plan/census](files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/current-music-plan/CURRENT_MUSIC_PLAN.md)
separates65 registrations from formal tune mapping and final audio acceptance.

## Restore sources without private assets

Restore the predecessor effect checkpoint and its pinned family/33/106 chain
first. This bundle pins all497 inherited paths plus two previously published
references (integer-LFO helper and historical MUSIC_STATUS) by exact Git blob/SHA256. Exact-context hash-bound diffs
and byte-identical aliases reconstruct new authored paths without duplicating
their bases. The installer verifies all inputs/results, refuses collisions and
requires a fresh destination; it never downloads originals or generates media.

```
python restore_sources.py --bundle THIS_BUNDLE --manifest-sha256 EXPECTED_SHA256 \
  --base-workspace VERIFIED_EFFECT_RESTORE --repository CHECKOUT_AT_b67c249 \
  --out FRESH_WORKSPACE
python test_restore_sources.py
python test_source_smoke.py --workspace FRESH_WORKSPACE
python test_merged_smoke.py --workspace FRESH_WORKSPACE --out NEW_CHECK_OUTPUT
```

`RESTORE_VALIDATION.json` distinguishes the fresh source/host checks from the
preserved MIPS/native/GUI reports. Reproducing private waveform/link/audio/GUI
procedures additionally needs authenticated owned originals, generated private
inputs, pinned toolchain and any required explicit authorization; none is
provided by this source bundle. The copied comparison scripts retain historical
absolute private paths/output destinations, not hidden substitute assets.

## Exclusions and fresh-check boundary

No original game/BIOS/ROM/SSF, PCM/audio, PNG/GUI byte rows, raw RAM/state, media,
objects/executables, generated scores/samples/profiles/index/microprogram arrays,
raw instruction/tick traces, original640-byte index preimages, copied oracle
bodies or credentials. Necessary bounded scalar patch constants remain in own
diagnostic code. Positive historical manifests do not expand the sealed allowlist.
Excluded private generated inputs are required for many historical MIPS/loader/
audio procedures; restore success does not claim those are freshly repeated.
`RESTORE_VALIDATION.json` states precisely which source/schema and synthetic host
tests ran. No fresh media/GUI/listening/adoption or external publication occurs.
