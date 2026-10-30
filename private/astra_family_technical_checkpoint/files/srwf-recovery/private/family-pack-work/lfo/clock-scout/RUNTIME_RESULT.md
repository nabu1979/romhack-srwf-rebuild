# Actual v2 scout result — safe terminal, startup-only timing

2026-10-30. **Current disposable trial closed; unchanged baseline cold boot and clean exit verified.** No fast-LFO/pitch/audio qualification.

- The scout serviced **13 startup callbacks**, then native-init guard alone (`guard_bits=0x80`) terminated it before the title/custom route. Observed active0, configured2, lost0, fault10, cleaned1 and cleanup_pending0 establish owned halt and completed native unregister.
- Maximum entry delay: **2,549 /8 ticks**. RAM-scout endpoint delay: **2,586 ticks**. Measured interior span74 ticks, post-endpoint interior37 ticks. Overflow0, early0; all13 exceed the exploratory96-tick statistic. These include instrumentation and are not WCET, actual pitch-store latency or musical pass limits.
- At01:18:30, ordinary title→Options→SoundSelectNo17 record14 playback had progressed while services remained13 and active remained0. Existing own record14/quality15/init1/bound1/fault0 were observed. This proves subsequent normal progress and terminal service stability, **not active custom-workload timing**.
- Scout guest closed01:19:40 without state save. An unchanged family-baseline fresh process boot began01:20:35; native attract/title/options and No17 record14 were verified. Ticks advanced `0x3dff→0x3e0c`, source steps `0xd536→0xd542`, fault0. Baseline settings observed01:23:30:8MiB,100%,33.87MHz; no scout-specific settings screenshot is claimed.
- Baseline GUI closed **01:26:39**, Save State For Resume unchecked; no DuckStation windows remained. GUI ownership released. No RAM export, savestate, audio capture, new pitch/SPU write, checkpoint/media overwrite or external publication.

## Why the trial stopped

Authenticated original init at80102CC0 reads16-bit INIT at80102CD4 and branches nonzero to the no-op return80102D88. Successful v2 ownership cleanup proves INIT1. Six finite original-instruction tests reproduce the current guard's terminal and confirm the original nonzero branch performs no hardware/callback mutation. This was an **over-conservative unconditional init entryguard**, not observed timer2 takeover or proof that the architecture is impossible. The dynamic caller PC was not captured; eight static callers of the native wrapper are listed, not misrepresented as a runtime trace.

A branch-aware successor remains a separate candidate with new source/tests/hashes/review. It must not weaken unknown-owner behavior or reacquire within this trial. Current v2 source and evidence are frozen for checkpointing. See `native-init-diagnosis.json` and `INDEPENDENT_REVIEW.md`.

## Identity and limits

- Authored scout SHA256 `e358e891c766f218a1acc8721e3b7da88e25af1d243e28437fcc300896b88c9d`.
- Composed resident SHA256 `09e4a27682724e47b7080ab6204904710b3876e72d88cf494ae10dd79c36a29b`.
- Private runtime media SHA256 `c627ee662118f162991a68f0ba918f4be1bf52b23567741520ff7206adc8b0fd` (media excluded from authored checkpoint).
- Source/ISA model23 groups/163 fixtures, exact composed loader19 cases, and independent1024 foreign-mask combinations passed before runtime. They do not substitute for unmeasured custom-load timing.

Service-relative rearm drifts phase. No fixed128-sample edge cadence, monotonic source clock,172Hz LFO delivery, first-onset/release-tail behavior, SPU-store timing, global spare-timer claim or arbitrary-state restoration was established. Detailed operator-transcribed own aggregates and timestamps are in `runtime-result.json`.
