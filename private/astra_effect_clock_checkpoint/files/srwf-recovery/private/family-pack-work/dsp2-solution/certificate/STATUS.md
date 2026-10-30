# Checked F DSP2 certificate — independently reviewed diagnostic gate passed

2026-10-30 02:21 UTC. Implementation remains isolated to this directory; no
canonical, frozen, original, game-media, GUI or external publication changes.

- `checked_dsp2.py` recomputes actual source/DSP/score/profile/region-map evidence,
  full-signed16 aggregate input bound and matrix headroom. JSON success flags and
  rehashed tampered reports cannot emit C; emission regenerates all checks.
- 24 tests PASS normal and Python -O. Relocated/renamed input paths produce
  byte-identical certificate/C output. Pointer/macro aliases and changed actual
  velocity/range data are rejected, not hidden behind parallel JSON metadata.
- Bound 672 first /544 steady, ±4410 source samples under TOTAL serialized note/
  controller order. Gate+release+2jitter190908 samples < loop1963157364/625.
  The new checker independently verifies selected program/pan/bend/wheel/CC state
  fixed point and has one additional future control traversal for last tails.
- 23 entries, active11/16/17, minimum TL149/171/171, effective pan0/31/15;
  max native voice volume3647/16383. Strict C99 generated-sidecar compile PASS.
- Runtime owner has stable API/schema and hashes; independent reviewer has files.
  Physical timing/external-injection preconditions remain explicit, unproven
  conditions; no physical timing acceptance is claimed. Canonical 51/14 remains unchanged.

See README.md for integration and command lines, MANIFEST.json for identities.
The exact checker/certificate is covered by the independent complete diagnostic-
chain GO in ../INDEPENDENT_DIAGNOSTIC_CHAIN_REVIEW.md. This is only a bounded
private diagnostic gate, not production/default/audio or physical-clock approval.

Independent review correction: controller dispatches now explicitly share the
same globally shifted nominal ±4410-sample contract as score notes/program/bend
and derived KOFF. Total order alone cannot justify excluding a much-later
nominal controller from an old release. A note/KOFF-only contract is rejected.
24 tests pass again in both Python modes, relocation remains byte-identical, and
the regenerated sidecar compiles. Reviewer has the corrected frozen source.

Clock-domain precision: the exact contract now names original source SCSP/EG
44100-sample time. README includes the future-CC inequality. Neither native
nominal cadence nor existing IRQ scout evidence proves the global timing error.
No target physical timing or newly solved source physical clock is claimed.
Tests24+24 and strict sidecar compile pass again after this metadata correction.

Final source remains frozen: checker524e0ba69af3f3a11acbe3417ac785758ffcd47a2f45ae8016feca1a833e25b6,
certificate5e686c1aa8e97bdf7fda588d9e2a2ee85f6ee39ce206fd9ce7ebba23b29e6843.
Independent final domain-contract rejection/recomputation/relocation/normal-O
CLI reproducibility checks passed. Actual diagnostic playback/media outcomes
are owned by the parent workflow; this checker does not infer them.
