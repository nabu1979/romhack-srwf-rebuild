# Dynamic per-region values, accepted-profile boundary

2026-10-28. New isolated `slp` code accepts explicit immutable region/keyfit/
velocity/bend tables; `slp_native_bind` connects it to the experimental native
adapter. No production hook or media is changed. Files:
[`srwf_layer_profile.h`](../driver/srwf_layer_profile.h),
[`srwf_layer_profile.c`](../driver/srwf_layer_profile.c),
[`srwf_layer_profile_native.c`](../driver/srwf_layer_profile_native.c).

## Semantics retained

- Region IDs select ADSR/keyfit and source parameters independently of shared
  sample IDs. Missing region/key coverage fails; no nearest-key fallback.
- Fresh channel volume/expression/combined cache127, unset-pan layer fallback,
  explicit CC7/11 integer recomputation, CC10 mapping and source volume algebra
  remain the accepted calculation. Sequence-volume128 remains that profile's
  assumption, not a newly measured game command.
- Program changes retain the already converted channel bend word; subsequent
  bends use the channel's current program range. The explicit word→Q12 lookup
  retains the accepted PS1 ratio approximation rather than claiming exact SCSP
  pitch-register equivalence. See [source bend state](SOURCE_BEND_STATE.md).
- CC1 returns a per-voice-update request, not persistent channel modulation.
  The native adapter owns note-local wheel-gate state. New gated notes start off;
  CC1 changes only existing notes/tails. Ungated regions remain modulated. Explicit
  `phase` is a wrapping Q0.32 cycle, with upper8bits selecting the accepted waveform
  approximation. The profile never advances or guesses time itself.
- Tail application uses only volume/pitch, never ADSR rewrites. The profile still
  computes ADSR for the normal onset/live path; the separate tail guard omits it.

`slp_init` checks whole supplied tables before publishing state: bounded counts,
source identities, regions, integer gain domain, sorted unique region/keyfit and
bend entries, velocity ranges, supported LFO shape/depth/frequency, and all128
bend values for every declared source program. Unavailable settings are refused.
Underlying memory must stay unchanged/alive. No parser installs or executes
untrusted profile instructions.

## Mio regression, no new quality tuning

[`prepare_mio_layer_profile.py`](../tools/prepare_mio_layer_profile.py) reads
existing private generated tables and verifies their exact bytes against the
accepted v007 resident core:
`0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1`.
Region parameters, all125 keyfits, the128-entry velocity curve and both bend
ratio tables are reused unchanged. Output is private C/manifest only: 21 regions,
125 keyfits and235 unique bend words. It is not a new converter or envelope fit.

The C regression calls the actual legacy `values()` implementation read-only
and compares it against `slp_values`: **635,000 combinations match in every
output field and acceptance/rejection outcome** (125 keys ×127 velocities ×5
bend values ×4 phases ×2 modulation states). This confirms extraction of the
accepted arithmetic, not source-hardware fidelity.

Asset-free tests also check shared-sample/different-region ADSR, cached-volume
initialization, invalid profiles, no state/output mutation on rejection, and
explicit program/bend persistence. The fake-native bridge test exercises new
note→CC1→later new note, ungated regions, explicit phase refresh and release-tail
CC1 with no ADSR write. ASan/UBSan and strict GCC warnings pass. Existing Zig
MIPS1 freestanding compilation succeeds. Native game audio remains untested.

## Remaining explicit gates

No all-record profile generator is enabled. Other records need verified
per-region/key envelopes, velocity tables, source pitch and instrument flags.
The accepted common-phase LFO approximation only supports its audited frequency
and shapes/depths; unsupported frequencies, noise, different topology, software
PEG/PLFO, portamento and source DSP behavior are **not** silently approximated.
The generic table API cannot by itself certify the provenance of caller-supplied
ADSR/ratios. A generator must preserve source evidence and reject unsupported
features before emitting those tables.

Whether to extend the current static SPU ADSR approximation to other envelope
shapes, adopt another oscillator approximation, alter reverb/DSP treatment, or
accept pitch/rate/voice-budget compromises is a separate quality decision. None
was selected here. No source timing phase, waveform quality or loop continuity
is inferred merely from the host regression.

## Reproduction

Run `python tools/prepare_mio_layer_profile.py` with existing private inputs.
For `test_layer_profile.c`, link only `srwf_layer_profile.c`. For the Mio optional
test, link `test_layer_profile_mio.c`, `srwf_layer_profile.c`, private generated
`mio_layer_profile/profile.c`, private `native_trial_data/srwf_trial_data.c`, and
legacy stream/score/native/owned/shadow/lease modules. The test includes the
legacy player implementation itself; do not link it twice. The native bridge
test links profile/bridge plus layer native/clock/source tempo/stream and native
voice/release-tail/owned/shadow/lease modules. Use C99 strict warnings and
`-fsanitize=address,undefined -fno-omit-frame-pointer`, then run with
`ASAN_OPTIONS=detect_leaks=0`.

## Catalogue feature census

`tools/audit_layer_profile_coverage.py` reads first and steady source plans and
classifies only used regions against the existing bounded decoder/fit features.
`manifests/layer-profile-coverage.json` lists exact unsupported reasons. A passing
record is not a converted or accepted track: per-key fitting, source pitch,
sample edge cases, scheduler timing, effects and resource placement still need
validation. This prevents treating a dimension-only extension as a new quality
policy, or labeling every ungenerated profile as inherently unsupported.

The examined diagnostic-only CC0/5/6/98/99 dispatch (SDDRVS `0x2c5c`) is accepted
without changing musical channel state; CC32 remains fixed-bank zero only. Tests
cover nonzero diagnostic values and state preservation. This is source dispatch
reuse, not a guessed controller fallback.
