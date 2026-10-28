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

## Next decision gate

A one-event native SPU playback diagnostic can test this explicit approximation,
then the full representative song must be judged in-game with original SE/voice
ownership. Neither offline fit nor the corrected host audition proves native
SPU reproduction. Do not replace the current entire bank's ADSR from this one
case, silently introduce a software SCSP emulator, or declare all-music viability.
No8MiB requirement or hardware expansion is inferred from this result.
