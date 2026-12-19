# All65 common-callback host differential

This is a new locally reconstructed test stage, not the missing previous 92-file
checkpoint, a source-faithful audio certification, or a playable media release.
The source registration number is not a formal PS/SS cue mapping.

## Required inputs and admission

- The unchanged 70-file `common-current` source lock must verify.
- Both authenticated original SS F input files must be present locally.
- The complete 65-record regenerated cache is admitted under the separate new
  `canonical-candidate-v3` identity, SHA256
  `2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab`.
  The old exact-cache guard remains failed: 14 record roots match and 51 do not.
- The parent's four reconstructed `../src` source/header files must be frozen
  during the run; their SHA256 and all compiled source hashes are rechecked.
- Existing host `cc` with ASan/UBSan is used. No new installation is required.

Do not rewrite an old lock or normalize failed cache content to force admission.
The old full-cache failure is not relabeled. The new candidate integrity helper
checks every current cache byte, both saved source closures, authenticated
originals and the independent audit report. This runner separately compares all
65 sidecars and the two canonical descriptor hashes to saved golden identities
before and after execution. It does not call, replace or monkey-patch the old
`verify_cache` or `descriptors.generate` entry. The unchanged old first-onset
probe must additionally match its complete saved 65-row golden and summary.

## Run

```sh
PYTHONDONTWRITEBYTECODE=1 python \
  srwf-recovery/private/reconstruction-v5/catalog-tests/run.py \
  --out /absolute/workspace/srwf-recovery/private/reconstruction-v5/catalog-tests/fresh-output
```

The output must not already exist and must remain beneath this test stage.
Generated profile C, streams, sidecars, assembly, objects and binaries contain
private derived music or original-derived tables. **Do not publish the output
folder.** This stage performs no external write.

## Differential contract

The same rebuilt runtime executable runs twice from fresh process storage:

1. Legacy `lp2_step` repeated 8 or 9 times at one fixed `now` per callback.
2. Reconstructed `lp2_callback` with the same number of source steps and `now`.

The final fixture retains the existing nominal native fraction:
`fraction += 44100; steps = fraction / (88 * 60); fraction %= 88 * 60`,
advancing `now` by 735 output samples. This yields 8 or 9 source steps with the
fraction retained across songs. It is still a host schedule, not a measurement
of physical PS/SS callback jitter or cycle budget. Earlier `run-01` used an
explicit alternating 8/9 fixture; its exact source snapshots remain alongside
that separate passing result. Optimized Python and `NDEBUG` C builds are refused.
Each registration runs its complete first traversal and one steady traversal;
nonloop registrations drain logical gates. The final callback may include the
start of the next loop, identically in both runs. A 120,000-callback safety limit
is an explicit failure, never a completion claim. Each song also pauses/resumes
once after first onset and is stopped/closed before the next song.

The native allocator is a clearly fake 24-voice round-robin model, deliberately
observing every reassignment to exercise stolen-lease handling. It is not the
real game's priority/SE allocator and models neither the SPU envelope nor sample
end. Retained release tails are never assumed physically idle.

Read-only linker wrappers retain the strict-policy callback identity guard.
They observe note, controller, program, bend, gate-off/cancel and native onset
order, plus effective per-voice value transitions. Only repeated identical-value
apply counts may differ. Field-by-field serializations of each callback state and
final state are hashed without pointer or structure-padding bytes; those hashes
must match. FNV64 is a finite diagnostic checksum, not a collision-free formal
proof. The parent independently has exact-state synthetic regression cases.

## Acceptance boundaries

All 65 registrations, including confirmed original Mio **SS31**, are tested; old
Mio listening acceptance does not transfer automatically to this new driver.
Record14's above-Nyquist LFO warning must remain present. The 14 unstaged live
DSP input2/4 registrations remain **10,18,23,32,35,40,41,45,46,49,52,53,54,62**.
No effect implementation, new IRQ, curve/tempo/score adjustment or cue remapping
is introduced. RR0's conditional timing assumption remains unmeasured.

A host differential pass is not all65 audio, real native SE coexistence, game
lifecycle, physical timing, or ordinary DuckStation playback acceptance.

## Verified current result

`run-02-nominal/verification.json` passed under the fixed v3 candidate identity.
All 65 registrations completed the stated first/steady or nonloop-drain scope,
including 65 pause/resume and stop/close cycles. The two modes agreed on
269,186 native onsets, 3,911,010 source steps and 468,322 callbacks, with no
event/native/effective-value order or serialized-state digest differences.
Identical-value apply calls fell from 93,322,667 to 11,508,532 (87.668% fewer);
this is **not** an instruction-count, CPU-time or real-machine budget result.

The unchanged first-onset probe matched all saved golden rows and summary.
Source locks, both originals, every v3 cache byte, all 65 metadata sidecars and
both canonical descriptors revalidated before and after. ASan/UBSan were clean;
LeakSanitizer remains disabled for the environment constraint. Runtime 208.553s.

`test_contract.py` passed five refusal cases: Python `-O`, `-OO`, existing output,
stage-external output and C `NDEBUG`. No refused output/object was created.

The source-only positive allowlist is `MANIFEST.json`. It excludes every
generated descriptor/profile/stream/sidecar/object/executable and the private
original/candidate cache. No external save has been performed or authorized by
this manifest.
