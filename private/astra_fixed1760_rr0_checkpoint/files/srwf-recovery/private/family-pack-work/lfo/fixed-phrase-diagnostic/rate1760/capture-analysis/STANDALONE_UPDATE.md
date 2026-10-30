# Standalone follow-up after physical A-path observation

2026-10-30 approximately04:35UTC. **Retain1760 candidate: controlled standalone model clearly improves source-like time-varying spectrum versus the735-frame-held PLFO mechanism. Overall perceived quality is not accepted.** This refines the earlier mixed-capture inconclusive finding rather than reversing it on unsupported listening.

## New physical evidence supplied by parent

In a debugger-interrupted run of the same image, A nativeprogram17/VAB1/key78 returnsvoice5/mask0x20; apply has pitch0x06E0=1760/startunits0x5CEC (byte0x2E760); normal direct-mode KON writes execute; next Flush SPUStatevoice5 shows18949.22Hz/start5CEC/CurAddr5D02 and ADSRSustain100%. This rules out inactive/wrong-route A in **that observed run**, not retrospectively in the uninterrupted WAV. B/C remain to be observed. We did not independently operate the debugger.

## Standalone controlled comparison

No new asset, audio file or source was written. Arrays were computed only in memory. All output is code, hashes and scalar summaries under `/tmp`.

Inputs: frozen authenticated phase0/timer1 raw A/B/C source and nominal bend trajectories; authenticated old sample13 ADPCM (SHA97da0aab5ad284efe0aa9c87573f5a833a780307ffd35084655fd14edb79619f),840/839 native pitch conversion, pinned exact stateful ADPCM decoding/loop and Gaussian arithmetic; saved authenticated1760 Gaussian A/B/C.

To avoid a strawman, the principal alias comparator holds **only the PLFO counter** every735frames while granting it exact per-frame source bends. Initial phase/origin is identical and fixed, without time alignment or gain fitting. This generous comparator isolates cadence error. A separate all-pitch-hold comparator yields the same qualitative result. Five predeclared first-post-onset callback phases1/184/368/552/735 were checked without selecting or fitting a winner. These are examples of unknown callback phase, not an exhaustive bound or actual callback timing measurement.

Time-frequency power cosine versus the exact raw source,200–7600Hz,2048-sample STFT/hop512, full note gate, no local fit:

| Phrase | Held PLFO with exact bends | Five callback-phase examples | Fixed1760 |
|---|---:|---:|---:|
| A | .445779 | .437236–.467939 | .940867 |
| B | .447994 | .443408–.460080 | .942315 |
| C | .439149 | .439149–.467223 | .957413 |

The held PLFO changes the target pitch for approximately51.64–51.65% of samples, consistent with the known172.265625Hz source vs7.734375Hz alias mechanism. Mean Welch spectra alone remain deceptively similar (source/held .945/.912/.930 versus source/fixed .951/.945/.977). Temporal averaging therefore discards much of the feature the candidate repairs; the almost unchanged mixed-recording mean spectra are not a reason to reject it.

The variable-pitch Gaussian implementation matched the reviewed constant1760 Gaussian helper over10000frames with zero differences. Original source manifest, new manifest, pinned helper, sample and trajectory hashes were authenticated. This is scalar-model consistency, not a new independent emulator oracle or physical SPU capture.

## Tradeoff remains material

Without gain normalization, fixed1760's200–7600Hz power is A−2.877/B−3.388/C−2.676dB relative to raw source; the cadence-only alias model is approximately−1.49dB. Thus fixed1760 adds **1.39/1.89/1.18dB** loss in that band, besides deliberate high-band truncation and chosen phase. Unaligned waveform SNR also improves, but is not a listening score because Gaussian startup/phase and arbitrary source phase matter. No ADSR, TL/velocity/master/pan, source/native DSP/reverb or actual physical score/Flush timing is modeled here.

## Smallest next comparison

Finish physical B18/C19 identity on the same candidate, without broad new media or architecture experiments. If they pass, the meaningful bounded quality comparison is **private isolated source / ideal alias / fixed1760 A–C**, with one declared origin and unchanged scalar gains, focused on correct rapid modulation versus added softness/bandwidth/phase differences. Existing unchanged full mix is too masked to ask the user to judge the fast-LFO repair confidently. Offline scalar comparison can qualify the mechanism; native ADSR/gain/release and final mix acceptance remain separate gates.

Artifacts: `compare_standalone_models.py`, `standalone-model-review.json`, `standalone-model-review.log`. No actual perception/listening claim, GUI, installation, publication or repository writes.
