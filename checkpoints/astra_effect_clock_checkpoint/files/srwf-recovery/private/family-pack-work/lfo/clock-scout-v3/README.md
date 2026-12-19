# Disposable timer2 latency scout — branch-aware v3

This isolated successor to `../clock-scout` is a RAM-only feasibility scout,
not a production audio hook, an LFO implementation or phase qualification.
The v2 trial terminated after 13 startup services on a redundant native init;
see the frozen v2 `RUNTIME_RESULT.md` and `INDEPENDENT_REVIEW.md`. V3 leaves
v2 files and media unchanged.

V3 hooks the authentic native-init decision pair at `80102CDC/CE0`, preserves
the original pre-delay branch decision and its `v0=0` delay behavior, and
allows the native nonzero/no-op route only when the entire lease provenance
is still valid. The original INIT halfword must equal exactly 1; zero or
unknown/lost provenance terminally invalidates before native mutation, without
unsafe hardware manipulation. Other ownership, guard, no-reacquire and
RAM-only callback constraints are inherited from v2. It records only bounded
own scalar counters, including init-no-op count and first terminal guard.

Timer2 uses halt `0x201`, run `0x210`, target `0x3000` /8, sampled
MODE–COUNT–MODE and rejection of any witnessed overflow. Its clock is
service-relative, not absolute or source-phase aligned; measured latency is
in sample ticks, not instruction cycles. A finite 65,536-service budget is
approximately 190 seconds at nominal clock, not a guarantee of elapsed time.
Inert terminal callback can remain registered until proven safe main-context
cleanup or cold boot. See the v2 README for the full retained contract and
limitations, and `WORKING_STATUS.md` for current verification and identities.

Baseline bound resident is preserved, appended candidate fits 387,072 bytes
within the 530,160-byte envelope; composed loader uses 39 scalar hooks and
3,172 wrapper bytes. Synthetic model results are not evidence of actual
workload, timing, audio, indirect/overlay entry behavior or hardware ownership.
No raw RAM export, savestate or full media upload is permitted by this trial.
