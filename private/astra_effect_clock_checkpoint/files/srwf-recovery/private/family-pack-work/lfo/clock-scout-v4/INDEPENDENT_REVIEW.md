# Independent exact v4 implementation review

2026-10-30 02:04 UTC. **CODE-LEVEL GO for ONE isolated, bounded actual
record14-bound workload trial, after exact private media packaging/readback
verification and root runtime authorization.** No blocking implementation defect
found. This reviewer performed no GUI operation, installation, media generation,
or external write. Not production, pitch-store, phase, WCET or audio approval.

## Exact identities

| Artifact | SHA256 |
|---|---|
| scout_codegen.py | `c130b00f4b9eb2aaed8405d617537fdd8a921cd64c764380106a83b2c0ec380c` |
| build_scout.py | `37f4e1cdad7211beb5b7caadea8792088fdf714f5fbbdeaf5aec82445ec12cd9` |
| scout_fixture.py | `350836c71ef67be23f386250a05f62744cfb561c3cdecefd53d9caa34bd991df` |
| test_scout.py | `207337736a68a2f7a049a18968bebe7317496b0e013282599b136b2ec3b22cb2` |
| validate_composition.py | `6ef1675ad2fa37db5dd906aa1def1c301f748b69a077a43bd95f75b587e7454b` |
| Generated scout | `7b0bcbfcbb66041beb6cc320f51f4eb686268e1f345af0ee89dde6e11c4ac349` |
| Composed resident | `26103654f9b244586f86ad15ff5595178b3eb3361b0725ddeafd3b02aa5b842d` |

The baseline unbound core is now pinned to 370688 bytes and SHA256
`e13c88e38a85f3c982368a9857fa620bb3858def1f936871927da6e312dac9fe`;
the bound prefix is pinned to
`52aa37249d4039ded23100463fc1a02fb5c321cfc037556cd5bac370942219c0`.
Workload symbol addresses are asserted against current build metadata.

## Independent checks

- All 34 unittest groups passed independently in 16.685 seconds, executing the
  generated code plus original registrar/dispatcher instructions against the
  explicitly modeled timer, BIOS and foreign callback bodies.
- Ten additional independent cases passed: both stable/other classifications at
  lateness TARGET-1, TARGET, TARGET+1 and the last no-wrap count65535; a late
  observation on the 65536th service still terminally stops for budget; TARGET
  loss at the end identity gate invalidates RAM only without scout hardware
  stores. Synthetic ticks are not instruction-derived elapsed time.
- All 19 exact composed-loader instruction-model cases passed independently,
  report `/tmp/srwf-v4-independent-trxu9bu9/composition-report.json`. Resident
  387072 bytes, 39 scalar hooks, wrapper3172 bytes; exact bound prefix retained,
  no modeled load hazards or direct main-image entries into guard second words.
  The latter is not an indirect/overlay entry proof.

## Reviewed behavioral change

Only the old endpoint>=0x3000 terminal criterion becomes an invalid-quality
observation. Segmented late counters and invalid_total remain bounded by the
finite service budget. Every other safety hard stop remains: generation/native
provenance, exact INIT halfword, callback/masks, MODE, early/missing target,
native takeover guards, and any witnessed overflow through final halt. Owned
halt/read-retained-flags/start ordering is unchanged. No callback native/BIOS,
SPU, score, pitch or baseline-state write is added.

TARGET is now read via LHU after native provenance/callback/mask authentication,
and immediately after initial programming. A mismatch stops RAM-only without
MODE teardown or unregistering an unknown owner. Registration postchecks skip
TARGET until setup; they do not examine unacquired timer state destructively.
Added s6 use is preserved by arm's aligned frame; s6/s7 in callbacks are covered
by the unchanged full GPR/HI/LO envelope.

The classifier requires the same positive nonzero session at previous
initial-start/rearm, current entry and endpoint, plus record14, initialized1,
bound1, busy0, fault0, custom_active1 and trial_fault0. Snapshot reads occur
under existing IRQ exclusion; no baseline synchronization writes or new hook
are introduced. First changed/unknown/busy intervals enter other_samples.
This bucket deliberately combines transition/uncertain/noncustom samples; do
not label it native-only or infer a particular causative workload from it.

stable_samples means matching **bound-state snapshots**, not uninterrupted
binding, unpaused score progress or source-phase correctness. Observe separate
source_steps progress and normal UI playback while the scout remains active.
Segment counters are updated only after a valid endpoint: normally
stable_samples+other_samples=services, but a hard failure between entry and
endpoint can leave their sum short. invalid_total must equal
stable_late+other_late. Histograms were replaced, not carried forward.

## Actual-trial closure required

One cold boot, standard emulator8MiB/CPU100%, normal No17->record14 route,
bounded own RAM diagnostics only. Continue to 65536 services unless an existing
hard stop occurs first; no new threshold/arming variants. Retain exact media
identity and settings, active bound14/progress evidence, final stable/other
counts/maxima/late counts and terminal reason. Verify active0 and stable
services over ordinary progress. An inert callback may remain until eligible
MAIN cleanup or shutdown; claim pointer removal only if observed. Close without
state save, cold-boot unchanged baseline, verify native/custom progress and
close cleanly.

A hard stop before a useful stable-bound14 subset is an inconclusive workload
measurement, not proof timer IRQ is impossible during music. Conversely, a
clean subset does not qualify service-relative rearming as fixed128-sample
source edges, 172-Hz source phase, real pitch-store delivery, production timer
ownership, audio equivalence or full-F music completion.
