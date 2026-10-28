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
