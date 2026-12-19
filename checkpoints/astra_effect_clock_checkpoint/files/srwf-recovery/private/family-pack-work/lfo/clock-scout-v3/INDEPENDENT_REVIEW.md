# Independent v3 source review

2026-10-30 01:38 UTC. **CODE-LEVEL GO for this isolated, bounded clock-only
actual trial.** Not production fast-LFO, absolute-phase, WCET, audio, or runtime
acceptance. No GUI, media installation, or external writes performed by reviewer.

Reviewed exact identities:

- `scout_codegen.py`: `f8a30f4ab936d3c697fc14ad584e8513d6bbc257c2d0cb59813a790e7fa06c06`
- Generated scout: `aa3931e37ef6f3b3b31a622cf63f39ab7a8a690fa26f0b4abc063928bbdb18d4`
- Composed resident: `68d537c14df4129350512a76211c756a076034f270e4c941394e5ab7d2763e75`

Independent execution: all 26 unittest groups pass (12.942 seconds); all 19
exact dry-loader instruction-model cases pass in an independent temporary
report. Resident 387072 bytes, 39 scalar hooks, 3172-byte wrapper; bound baseline
prefix exact, no modeled load hazards or direct main-image targets into guard
second words. Existing tests cover 182 synthetic fixtures; native/BIOS/timer
bodies remain explicitly modeled, not elapsed-time evidence.

The corrected provenance gate emits LHU of the original INIT halfword and
requires exactly 1. Acquisition and active-owner regressions reject 0x0101;
the old byte-only false positive is closed. Other current-table/function,
callback/mask, no-reacquisition and terminal ownership rules remain intact.

The hook is the authentic 0x80102CDC BNE and 0x80102CE0 delay pair. Its fully
transparent envelope uses captured pre-delay v0, then replays the original
branch and v0-zeroing delay. A redundant valid nonzero initializer preserves
the lease and native no-op return with no timer/IRQ-mask/native/BIOS mutation.
Nonzero but invalid current provenance invalidates RAM only. Zero invalidates
before the original 0x80102CE4 mutating path, without trying to repair INIT or
touching unknown-owner timer state. Full native-entry tests exercise both IRQ
states and assert these boundaries.

The earlier independent ownership/timing review still applies: owned halted
0x201 preserves flags; every observed overflow is terminal; subsequent one-shot
0x210 uses /8, target 0x3000, and no target reset. IRQ callbacks remain RAM-only
except owned timer/IRQ operations and contain no BIOS, SPU, score, or pitch work.
Deferred registrar cleanup is eligible main-context only. Finite service budget
65536 is unchanged; no reacquisition. Runtime must separately observe guest
terminal/stable aggregates and then verify the unchanged baseline cold boot.
An inert retained own callback is not pointer-removal proof. No actual trial
has been performed as part of this review.
