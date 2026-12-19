# Bounded PMON comparison screen

## Completed, host only

- Five pure integer tests, including589824 inverse-factor checks:
  `../pmon_feasibility.py`, `../test_pmon_feasibility.py`.
- Authenticated record14 first-traversal endpoint screen:
  `screen_record14.py`, `record14-ideal-report.json`.
  For98 active bends /196 endpoints, a single fixed two-level PMON factor with
  the existing rounded unmodulated carrier base has no exact common solution.
  Best ideal factors36771 and28699 have maximum errors5 and3 pitch units
  (about2.26 and2.41 cents). These assume arbitrary ideal post-ADSR samples;
  no decoded/interpolated waveform is proven. Retuned base-pitch mapping or
  bend-dependent levels are different constructions, NOT ruled out here.
- Existing single-voice ownership limitations:576 geometry combinations,
  23 adjacent pairs,92 ASan/UBSan cases; see `PAIR_ADMISSION_REVIEW.md` and
  `host-test-report.json`. No common runtime sources were edited.

## Remaining finite questions, not an alternate-driver project

1. Pair admission and synchronous either-member PMON revocation under existing
   native allocation/SE policy: checklist in the pair review.
2. One fixed-rate modulator waveform: validate actual ADPCM decode history,
   Gaussian interpolation, post-ADSR amplitude, muted L/R output, all256 phase
   positions and block-loop seam against a source oracle. lcm(28,256)=1792
   samples/64blocks/1024bytes is only period/storage arithmetic, not a sample bank.
3. Source multiplier and integer pitch error across bends, starts and tails;
   do not trade a hidden approximate pitch policy for apparent timing exactness.
4. Phase/KON/ADSR/bank lifetime: hardware per-sample updates remove CPU edge
   dispatch jitter but do not automatically preserve a free-running source LFO.

## Architectural comparison after the one branch-aware IRQ replay

IRQ pitch-only uses no extra voice and narrowly writes guarded owned pitch, but
requires a timer lease, absolute source clock, deadline/lead logic and coping
with native IRQ blocking. PMON supplies sample-rate modulation independent of
CPU dispatch, but requires an extra adjacent voice, shared mask ownership,
synchronous allocator cleanup and waveform/phase proof. Under unchanged SE/voice
and no reserved-voice constraints, neither is automatically lower-intrusion.

V2 clock observations cover13 startup services only. Endpoint maximum2586/96
=26.9375 samples (~0.611ms), not a measured pitch store, workload worst-case,
universal WCET or a one-sample acceptance verdict. Its unconditional native-init
hook stopped an idempotent call. One branch-aware replay is justified; do not
iterate indefinitely or select an architecture before that bounded evidence.

Generated host binary under `generated/` is private and excluded from any
source-only manifest. No actual PMON audio, GUI, media or hardware work performed.
