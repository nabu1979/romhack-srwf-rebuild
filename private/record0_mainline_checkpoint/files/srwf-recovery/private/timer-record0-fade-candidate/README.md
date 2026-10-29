# Record 0 native volume-ramp bridge (local candidate)

Separate from frozen GP candidate. Same temporary PS cue 14, same record 0 score,
profile, samples and archive. No claimed official song mapping, no all-song or
full-loop audio acceptance. Accepted v007 and previous candidates remain unchanged.

The GP candidate ran without its previous CPU exception, but note ID 1053 was
rejected by `snv_note_on` while native sequence context flags +0x98 contained 0x20.
The original game requests this volume ramp through 0x80054e90. Its updater is
0x800fabe8(owner, track=0). Native tick normally reaches it only behind native
sequence-playing bit0, which the END-only custom context deliberately lacks.

This candidate calls that updater once in the original 60 Hz tick tail, only for
the selected live owner/context/VAB with flags exactly 0x20. Resulting +0x5c/+0x5e
left/right master values are applied to the custom profile before its next source
steps, updating held owned voices as well as subsequent notes. It does not set
native playback bit0, run the native parser, clear flag0x20, or invent fade math.
The native updater's existing owner/VAB/reserved-voice selection remains intact.

Startup still requires flags zero. The candidate-local native-note adapter permits
only additional flag0x20 during continued playback; all other flags are rejected.
Unknown flag/context transitions unbind custom dispatch rather than clearing native
state. No broad change to shared/frozen native-voice code is made.

The frozen runtime-adapter logic is compiled with its dispatch symbol renamed to
`srwf_layer_tick_dispatch`; the entry bridge owns the native dispatch name. The GP
Play shim remains. Native hooks remain the original 21 sites.

Tests are separate: linked bridge order/guards use mocked ramp/master/clock calls;
original native ramp tests are independent. Neither is audible or hardware timing
proof. Candidate GUI acceptance is pending.

## Pre-GUI gates

Resident SHA256 `0e763b0c5ef51d9c9ff567d8ff6abd3f9c38fbe18a5681afd83eb0207c06fe25`.
Whole-media SHA256 `f27ac81a6f67d0b67b2c24f901caff212d9d46ed23d3dcdcc238ced53177cfba`.

- Actual linked bridge 7 bounded cases: order, one update per call, known flags,
  identity guards, master failure; callees mocked and stated in report.
- Actual linked start/initial control steps/same-owner native handoff/restart/
  stop/close, fixed GP, route and invalid tempo guards passed.
- Loader 13 failure/success cases, MIPS-I function scan, GP-writer audit, complete
  media/payload readback passed. Only prepare's existing GP scratch plus three
  existing GP restore sites remain; Play shim preserved.
- Independent source/hash/site/asset review passed.
- Independent `../timer-native-fade-audit`: four original-machine-code ramp cases
  (127→0/127 ticks, rounded -50/127, lower clamp, upward) passed; foreign owner/VAB
  and reserved voices unchanged; shadow left/right dirty3 only, no KON/KOF/direct
  SPU writes; original bit20 retention preserved. Actual C profile/layer/runtime
  master tests passed for held/new notes at64/32 and0/0, retaining pitch/ADSR and
  unrelated shadows. Native allocation in that C test is synthetic.

GUI still pending. Finite acceptance: normal target cue, pass previous failure at
note1053, normal fade/exit without CPU exception or strict fault, then restore v007.
No full-loop or audible equivalence claim follows from these pre-GUI tests.
