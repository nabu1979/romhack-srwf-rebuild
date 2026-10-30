# Conditional music findings: fixed phrase and DSP2

Source-only review of the latest local diagnostic reports, 2026-10-30. The goal remains all F registrations, but neither diagnostic changes the default 51 admitted / 14 refused policy or establishes whole-game quality. Fast-LFO clock scouts remain unadopted; a particular failed scout is not a proof that every clock architecture is impossible.

## Record 14: what advanced and what did not

The older MUSIC_STATUS description ends at capacity/design exploration. The later rate1760 candidate has a verified generated route, a finite mixed capture, a controlled standalone model comparison, and a separate interrupted DuckStation run in which all three intended derived samples reached native KeyOn with the expected start/pitch, direct emulated KON, and brief SPU address advancement. This supersedes the earlier report's statement that B/C physical routing had not been observed. It does not prove the route or contribution in the separate uninterrupted mixed capture, full gate or release, free-running source phase, actual hardware, or user-perceived fidelity.

The isolated controlled model favors fixed1760 for time-varying rapid modulation relative to a generous 735-frame-held PLFO comparator; it also has added softness, limited bandwidth and a chosen phase. The mixed recording does not establish a material fast-LFO quality improvement. None of the model metrics is an audio-reproduction guarantee.

Remaining acceptance: a bounded isolated source/alias/fixed comparison with declared origin and unchanged gains, followed by appropriate listening and native ADSR/gain/gate/release checks; verify resource capacity and lifetime/fragmentation with normal SE/voice coexistence, transitions, replay and loops in the target environment. Do not truncate release or remove shared SE to force fit. Adopt only if the tradeoffs and operational gates are actually accepted; retain refusal otherwise.

## Record 10 DSP2: checked but conditional

The local record10 work goes beyond a theory: a recomputed semantic/input-bound certificate and checked gain-matrix diagnostic were independently reviewed, linked, and compared against a dry control in finite native playback. DSP2 EON is off in the matrix diagnostic because that contribution is represented by the matrix, not because DSP2 is declared absent. Original MUSIC_STATUS already reflects this progress and the mixed/unfavorable comparison; no uniform quality improvement or perceptual approval was established.

The bound depends on unchanged verified source program, mixer/routing, controls and absence of external DSP2 injection, and on a single globally shifted nominal source-SCSP/EG 44.1-kHz timeline with every serialized note/controller/program/bend dispatch and KOFF within ±4410 source samples. This condition is not measured physical-SPU timing. Target interpolation/EG/LFO, integer rounding, omitted wet latency, source clipping and timing remain approximations. Acceptance still requires establishing or explicitly restricting those conditions; rejecting changed/unknown inputs; meaningful controlled listening; and actual SE/voice coexistence, explicit Stop/retirement, restart/loop and full resource/lifetime checks. Do not interpret the dry fade or a replay command alone as physical retirement or score reset.

## Smallest safe generalization

For each next registration, independently inventory its actual score, waveform, controls, buses and overlapping lifetimes; certify any reusable semantic/routing and timing assumptions against its own artifacts and calculate its own resource/input bounds. A fixed phrase may be generated only for an explicitly matching key, bend, phase and timing contract; do not silently widen record14's guard. Reuse a matrix only when that registration's recomputed certificate supports it; do not borrow record10's bound or treat unknown live buses as dry. Re-run shared ownership/transition tests and a bounded native quality comparison before changing its admission. This is a per-case extension of a common checked mechanism, not a record-number exception or a blanket acceptance of all 65.

Evidence: `lfo/fixed-phrase-diagnostic/rate1760/PHYSICAL_ROUTING_RESULT.md`, `capture-analysis/REVIEW.md`, `capture-analysis/STANDALONE_UPDATE.md`; `dsp2-solution/INDEPENDENT_DIAGNOSTIC_CHAIN_REVIEW.md`, `candidate-stage/DSP2_AUDIO_COMPARISON.md`, `candidate-stage/GUI_RUNTIME_RESULT.md`, and `certificate/STATUS.md`.
