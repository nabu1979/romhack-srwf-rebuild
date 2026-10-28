# Native SPU envelope viability: one representative event

This is a bounded parameter-model comparison, not game playback or sonic
acceptance. `tools/ss_spu_event400_fit.py` compares program6/event400 using actual
source TL44 against the source-core EG model verified by a constant-sample probe.
No source audio/assets are committed. Private output: `spu_event400_fit.json`.

Current independent-stage search candidate is ADSR1 `0x27FF`, ADSR2 `0xCFAA`,
fixed gain0.98935. The earlier TL0-only diagnostic `0x502A` is not the current
candidate. This is not a joint global optimum or a mapping for every note.

| Metric | Source model | SPU candidate model |
|---|---:|---:|
| Attack to10% | 12.698ms | 4.694ms |
| Release to−60dB | 231.43ms | 143.97ms |

Attack amplitude RMS difference is0.08364 of peak, maximum0.17037. Source peak
gain including TL44 is0.154296875. The native attack shape differs materially;
a scalar gain close to unity does not correct it. A time-only fit and an
amplitude-error fit can choose different release parameters.

## Current accepted bank versus this experiment

2026-10-28: v006 was accepted for the representative battle (user1793182122.543909). The generated production `private/native_trial_data/source_tables.json` uses event400/sample12/key60 ADSR **27FF/D02B**, not this document's alternative27FF/CFAA. The143.97ms release metric above must not be attributed to v006. Production timing-fit targets/actual are attack47.53/46.44ms, sustain−20dB5.050/5.700s, release−60dB231.29/251.70ms. Timing-fit scores are not full curve or game-output measurements.

The next read-only diagnostic compares the actual production event at TL44 and the same gate against the original source model. Preserve the accepted bank while measuring attack/release thresholds and curve RMS; do not rewrite it from an obsolete experimental candidate.

## Historical decision gate

A one-event native SPU playback diagnostic can test this explicit approximation,
then the full representative song must be judged in-game with original SE/voice
ownership. Neither offline fit nor the corrected host audition proves native
SPU reproduction. Do not replace the current entire bank's ADSR from this one
case, silently introduce a software SCSP emulator, or declare all-music viability.
No8MiB requirement or hardware expansion is inferred from this result.

## Production parameter diagnostic (no rewrite)

`tools/diagnose_production_event400.py` reproduces [metadata](../manifests/production-envelope-diagnostic.json) using private source inputs. Same TL44, gate557.14ms; no fitting, time warp, parameter search or media changes.

| Threshold | Source model | Production SPU model |
|---|---:|---:|
| Attack10% | 12.70ms | 4.65ms |
| Release−20dB | 78.68ms | 174.51ms |
| Release−60dB | 231.43ms | 235.85ms |

Thresholds are relative to each actual key-off level, unlike the planning fit's initial-level targets. Peak-relative curve RMS: attack0.08515, release0.08657. Matching the quiet endpoint does not imply matching the mid-release shape. A constant gain does not correct this discrepancy. This identifies a bounded fidelity candidate, not a proved audible defect in accepted v006. The source model's global EG phase and the existing SPU phase/decay approximation remain limitations; no real SPU capture is claimed.

Recommendation: preserve v006 and compare one alternative envelope separately only if pursuing fidelity improvement. First verify the parameter model against native envelope behavior; do not change the entire bank, pitch, gain or shared reverb at once. Other remaining approximations are common-phase60Hz LFO and static bend-zero key-rate EG. Current source-derived onset tuning audit does not show a major root-pitch error, and old v003 recording drift must not be treated as a new v006 defect.

Compatibility is a separate gate: sustained loop/return/load, CPU and SPU budget beyond this representative battle, controls outside the fixed12program/21sample/125key-fit trial, and F-final native contracts remain unproven. Full-song migration is not automatically accepted by the v006 confirmation.

## Finite release-only comparison

`tools/fit_production_event400_release.py` enumerates54 shift0..26 × linear/exponential release shapes while holding production attack/sustain, gate, TL and gain fixed. [Results](../manifests/production-release-search.json). It compares complete curves without independent normalization; no media changes.

| ADSR2 | Release curve RMS | −20dB | −60dB |
|---|---:|---:|---:|
| Current D02B | 0.08657 | 174.51ms | 235.85ms |
| Minimum amplitude-error D029 | 0.02478 | 50.07ms | 89.46ms |
| Adjacent D02A | 0.02492 | 94.60ms | 148.19ms |
| Source | — | 78.68ms | 231.43ms |

No enumerated release setting improves the curve while keeping endpoint error no worse than current4.42ms (+one sample tolerance). The lower-RMS candidates shorten the source tail substantially. Therefore a new audible A/B media is **not yet warranted solely by this score**, and D029 is not adopted. This is a release-only finite result, not proof that no joint envelope/control approach could improve fidelity. Attack and held sustain remain byte-for-byte/model-curve identical in this comparison.

Separate integration risk: current `svs_apply` marks ADSR dirty even if values are unchanged, and the player refreshes held notes every tick. The target SPU's response to repeated writes must be checked before interpreting held-stage curves as actual playback. This is not evidence that acceptedv006 audibly fails. Released notes are no longer refreshed, so the isolated release comparison is still a useful conditional model diagnostic. Do not combine an integration correction and an envelope retune in one trial.

### Repeated-write boundary verified

`tools/verify_duplicate_adsr_flush.py` executes the original Flush twice after identical shadow writes/dirty0x35. Both calls emit voice0 ADSR MMIO1F801C08=27FF and1F801C0A=D02B. [Evidence](../manifests/duplicate-adsr-write.json). The approved DuckStation version [dd4a0eb77 SPU source](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/spu.cpp) calls UpdateADSREnvelope on both writes even when unchanged, and Reset sets counter0. Thus current held-note refresh can perturb envelope timing rather than simply maintaining an unchanged parameter. Actual audible magnitude in v006 is not yet measured.

Next bounded recommendation: suppress redundant ADSR dirty writes independently, retaining initial note setup, any real parameter changes and all foreign dirty bits. Verify native Flush/MMIO and ownership before considering a separate audition. Do not combine this correction with a curve fit, global effect changes or all-tone migration. Note-off removes the note from refresh, so this boundary does not invalidate the isolated release ranking above.

## v007 isolated refresh correction

`svs_claim` forces paired ADSR dirty0x30 for each new owned note. `svs_apply` only adds paired0x30 when either ADSR word differs, preserving all already-pending bits and normal volume/pitch refresh. This follows the original Flush's actual `andi ...,0x10` gate: an ADSR2-only0x20 dirty flag is insufficient. That intermediate candidate failed native-MMIO audit and was corrected before publication.

`tools/verify_native_adsr_refresh.py` runs the linked MIPS adapter and original Flush for six cases: new identical note, repeated unchanged refresh, each word changing separately, preexisting dirty preservation, and same-value retrigger. Other23voices are preserved. [Result](../manifests/adsr-refresh-trial.json). Host ownership/stale/ABA and60-second2297note tests pass with ASAN/UBSAN; leak checks are not claimed. Python90tests/1skip and actual-media13loader cases pass. BGM archive and all tone parameters/score/PCM/reverb are identical to acceptedv006.

The uniquely named v007 is an implementation-boundary comparison, not an envelope retune. Its direct Drive media upload was rejected; the source-only Colab route subsequently generated it. User1793190895.284179 repeatedly compared v006/v007 and perceived no difference. Do not repeat that audition or claim audible superiority. The [fidelity review](TRIAL_FIDELITY_REVIEW.md) evaluates remaining effects separately.
